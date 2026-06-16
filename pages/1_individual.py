import pandas as pd
import numpy as np
import streamlit as st
import seaborn as sns
import matplotlib.pyplot as plt
import requests
import io
from github import Github, Auth

@st.cache_data
def load_data(file_name,  **kwargs):
    auth = Auth.Token(st.secrets["GITHUB_TOKEN"])
    g = Github(auth=auth)
    repo = g.get_repo(st.secrets["DATA_REPO"])

    file = repo.get_contents(f'RP_Example/{file_name}')

    response = requests.get(
        file.download_url,
        headers={"Authorization": f"Bearer {st.secrets['GITHUB_TOKEN']}"}
    )
    response.raise_for_status()

    return pd.read_csv(io.BytesIO(response.content),  **kwargs)


cols = ['EID', 'Open Access', 'Publication Stage', 'Document Type', 'Author Keywords', 
        'Index Keywords', 'Author Keywords', 'Source title', 'Year', 'Title', 
        'Affiliations', 'Cited by']
df = load_data('LW-scopus.csv', usecols=cols)
df['is_OA'] = 'Open Access'
df.loc[df['Open Access'].isna(), 'is_OA'] = 'Closed'


# Introduction
md_txt = '''
# Individual Research Impact Report 
#### Researcher Name:
#### Report date: MM/DD/YYYY   
'''
st.markdown(md_txt)

md_txt = '''
This report was compiled using data from Scopus. 
Data from additional sources may be incorporated upon request.  

The items included in this report are provided as examples and can be customized to meet specific assessment needs

The report provides an overview of a collection of scholarly outputs and their impact. 
The analysis draws on information about the publications themselves, the journals 
in which they appear, and the scholarly sources that reference them.
Together, these indicators offer insights into the scholarly activities and influence of this body of work.
'''
st.markdown(md_txt)


# Pubs 
## Count and pub type
md_txt = '''
## 1. Publications 
'''
st.markdown(md_txt)
pub_count = df.shape[0]

md_txt = '''
#### 1.1 Overview of Publications
This section presents characteristics of the publications, including total publication counts,
the distribution of publications by publication type, and open access status.
'''
st.markdown(md_txt)

pub_plt_pt = df.groupby(['Document Type'])[['EID']].count().reset_index()
pub_plt_pt['%'] = pub_plt_pt['EID']/pub_plt_pt['EID'].sum()*100


data = pub_plt_pt['EID']
labels = pub_plt_pt['Document Type']
pie_colors = sns.color_palette('deep')
fig, ax = plt.subplots(figsize=(8, 5))
wedges, _ = ax.pie(
    data, 
    colors=pie_colors,
    #autopct='%1.1f%%',
    #startangle=180
)

# Add labels outside the pie
for i, wedge in enumerate(wedges):
    angle = (wedge.theta2 + wedge.theta1) / 2

    x = np.cos(np.deg2rad(angle))
    y = np.sin(np.deg2rad(angle))

    ha = "left" if x > 0 else "right"

    ax.annotate(
        f"{labels.iloc[i]}\n({data.iloc[i]}, {np.round(data.iloc[i]/pub_count*100)}%)",
        xy=(x, y),
        xytext=(1.4 * np.sign(x), 1.4 * y),
        horizontalalignment=ha,
        arrowprops=dict(
            arrowstyle="-",
            connectionstyle=f"angle,angleA=0,angleB={angle}"
        )
    )

with st.container(border=True):
    col1, col2 = st.columns([1, 2])
    with col1:
        st.metric("Total publications", pub_count)
    with col2:
        st.text("Publication Type Breakdown")
        st.pyplot(fig)

## OA
df_oa = df.groupby(['Document Type', 'is_OA'])[['EID']].count()
df_oa = df_oa.unstack(fill_value=0)#.stack().reset_index()
df_oa_cols = df_oa.columns.tolist()
df_oa_cols = [col[1] for col in df_oa_cols]
df_oa.columns = df_oa_cols
df_oa['sum'] = df_oa.sum(axis=1)
df_oa['open_%'] = df_oa['Open Access']/df_oa['sum']*100
df_oa['closed_%'] = df_oa['Closed']/df_oa['sum']*100
df_oa['open_%'] = df_oa['open_%'].round(1)
df_oa['closed_%']  = df_oa['closed_%'].round(1)
col_order = ['Article', 'Conference paper', 'Review', 'Book chapter', 'Editorial', 
             'Letter','Note', 'Erratum']
col_order2 = reversed(col_order)
df_oa = df_oa.reindex(col_order2).reset_index()

fig, ax = plt.subplots(figsize=(6, 4))
ax.barh(df_oa['Document Type'], width=df_oa['open_%'], label='Open Access', color='green')
ax.barh(df_oa['Document Type'], width=df_oa['closed_%'], left=df_oa['open_%'],
        label='Closed Access', color='grey')
ax.set_xlabel('Percentage of Publications')
ax.legend(ncols=2, loc='upper left', bbox_to_anchor=(0.15, 1.15))
for i, row in df_oa.iterrows():
    ax.annotate(
        f"{row['open_%']}% OA",
        xy=(93, i-0.1),
        #xytext=(65, 0),
        textcoords='offset points',
        va='center',
        ha='right'
    )

oa_rate = df.loc[df['is_OA']=='Open Access'].shape[0]/df.shape[0]*100
oa_rate = np.round(oa_rate, 1)

with st.container(border=True):
    col1, col2 = st.columns([1, 2])
    with col1:
        st.metric('Open Access Rate', f'{oa_rate}%')
    with col2:
        st.text('Open Access Rate by Publication Types')
        st.pyplot(fig)

## Yearly pub count 
md_txt = '''
#### 1.2 Temporal Trends in Publications
This section presents annual publication output, with publications categorized by type.
'''
st.markdown(md_txt)

pub_pt_yr = df.groupby(['Year', 'Document Type'])[['EID']].count()
pub_pt_yr = pub_pt_yr.unstack(fill_value=0).stack().reset_index()
selected_pts = ['Article', 'Conference paper', 'Review', 'Editorial']
pub_pt_yr['Document Type2'] = pub_pt_yr['Document Type']
pub_pt_yr.loc[~pub_pt_yr['Document Type'].isin(selected_pts), 'Document Type2'] = 'Other'
pub_pt_yr = pub_pt_yr.groupby(['Year', 'Document Type2'])[['EID']].sum()
pub_pt_yr = pub_pt_yr.unstack(fill_value=0)
cols = pub_pt_yr.columns.tolist()
cols = [col[-1] for col in cols]
pub_pt_yr.columns = cols

selected_pts.append('Other')

fig, ax = plt.subplots(figsize=(12, 6))
for i, col in enumerate(selected_pts):
    if i == 0:
        ax.bar(pub_pt_yr.index, height=pub_pt_yr[col], label=col)
    else:
        pre_cols = selected_pts[:i]
        current_bottom = pub_pt_yr[pre_cols].sum(axis=1)
        #st.write(current_bottom)
        ax.bar(pub_pt_yr.index, height=pub_pt_yr[col], bottom=current_bottom, label=col)

ax.set_ylim(0, 15)
ax.grid(axis='y')
ax.set_ylabel('Publication count')
ax.legend()

with st.container(border=True):
    st.text('Articles Published Per Year')
    st.write(fig)

# Citations
md_txt = '''
## 2. Citations 
'''
st.markdown(md_txt)
md_txt = '''
#### 2.1 Overview of Citations
This section presents common citation metrics. These metrics include:
- Total number of citations: The total number of citations received by all publications.
- Average citations per publication: The average number of citations received per publication.
- Publications with ≥1 citation (%): The percentage of publications that have been cited at least once.
- H-index: The largest number h publications that each have received at least h citations.
'''
st.markdown(md_txt)

citations = df['Cited by'].sort_values(ascending=False).reset_index(drop=True)
h_index = sum(citations >= range(1, len(citations) + 1))
tot_citations = df['Cited by'].sum()
avg_citations = np.round(tot_citations/df.shape[0], 1)
n_cited = df.loc[df['Cited by']>0].shape[0]
pct_cited = np.round(n_cited/df.shape[0]*100, 1)

col1, col2, col3 = st.columns([1, 1, 1])
with col1:
    st.metric('Total number of citations', f'{tot_citations:,}', border=True)
    st.metric('Average citations per publication', f'{avg_citations:,}', border=True)
with col2:
    st.metric('Publications with ≥1 citation (%)', f'{pct_cited}%', border=True)
with col3:
    st.metric('H-index:', h_index, border=True)

# JRN scopus percentiles
md_txt = '''
#### 2.2 Publications in Journals Ranked in the First Quartile
This section presents the number of publications that appeared in journals 
ranked in the first quartile by CiteScore. 
A first quartile journal is among the top 25\% of journals in its subject category 
based on CiteScore.
'''
st.markdown(md_txt)

f = 'data/LW-jrn-percentile.csv'
jrn_percentile = pd.read_csv(f)

q1_filed = jrn_percentile.loc[jrn_percentile['percentile']>=75].copy()
q1_filed['field'] = q1_filed['field'].fillna('Multidisciplinary')
q1_filed = q1_filed.groupby(['field'])[['pub_count']].sum().reset_index()
q1_filed = q1_filed.sort_values(by=['pub_count'], ascending=False)
top25_citscore_pub_count = q1_filed['pub_count'].sum()
#st.write(q1_filed)

fig, ax = plt.subplots(figsize=(8, 8))
sns.barplot(data=q1_filed, y='field', x='pub_count', orient='h', ax=ax)
ax.set_ylabel('')
ax.set_xlabel('Number of Publications')

with st.container(border=True):
    st.text('Publications in top 25% journals by CiteScore')
    col1, col2 = st.columns([1, 2])
    with col1:
        st.metric('Total number of publictations', top25_citscore_pub_count)
    with col2:
        st.text('Publications by Fields')
        st.pyplot(fig)
    
# Research areas
md_txt = '''
## 3. Research Areas 
'''
st.markdown(md_txt)

md_txt = '''
#### 3.1 Research Topics 
This section presents clusters of research topics identified from the co-occurrence of author keywords across publications. 
Keywords that frequently appear together are grouped into clusters, revealing major research themes within the publications.
'''
st.markdown(md_txt)

with st.container(border=True):
    st.text('Clusters of research topics detected from author keywords')
    st.image("data/vos_viewer/research_topics.png", use_container_width=True)


# Collaboration
md_txt = '''
## 4. Collaborations 
'''
st.markdown(md_txt)
md_txt = '''
#### 4.1 International Collaborations 
This section presents the author's country-level collaboration activities.
It highlights the geographic distribution of research collaborators and international research partnerships.
'''
st.markdown(md_txt)


collab = df[['EID', 'Affiliations']].copy()
#st.write(collab.loc[collab['Affiliations'].isna()])
collab_inst = [['EID', 'collab_type', 'collab_country', 'n_collab_country']]
author_country = 'Netherlands'
for i, row in collab.iterrows():
    eid = row['EID']
    affiliations = row['Affiliations']
    if isinstance(affiliations, str):
        affiliations = affiliations.split(';')
        countries = [aff.split(',')[-1] for aff in affiliations]
        countries = [country.strip() for country in countries]
        
        if len(countries) == 1:
             collab_inst.append([eid, 'Single-author', countries, len(countries)])
        else:
             if len(set(countries)) > 1:
                collab_inst.append([eid, 'International', countries, len(countries)])
             else:
                 collab_inst.append([eid, 'Domestic', countries, len(countries)])

collab_inst = pd.DataFrame(collab_inst[1:], columns=collab_inst[0])
#st.write(collab_inst)
collab_inst = collab_inst.explode('collab_country')
#st.write(collab_inst)
collab_country_type = collab_inst.groupby(['collab_type'])[['EID']].nunique().reset_index()
collab_country_type['%'] = collab_country_type['EID']/collab_country_type['EID'].sum()*100
collab_country_type['%'] = collab_country_type['%'].round(1)
collab_country_count = collab_inst.groupby(['collab_country'])[['EID']].nunique().reset_index()
collab_country_count = collab_country_count.loc[collab_country_count['collab_country']!=author_country]
#collab_country_count = collab_country_count.sort_values(by=['EID'], ascending=False)
#st.write(collab_country_count)

collab_country_type_pcount = collab_country_type['EID'].sum()

fig, ax = plt.subplots(figsize=(6, 4))

pie_data = collab_country_type['EID'].tolist()
pie_data_pct = collab_country_type['%'].tolist()
pie_labels = collab_country_type['collab_type'].tolist()
wedges, _ = ax.pie(pie_data, colors=pie_colors)
for i, wedge in enumerate(wedges):
    angle = (wedge.theta2 + wedge.theta1) / 2

    x = np.cos(np.deg2rad(angle))
    y = np.sin(np.deg2rad(angle))

    ha = "left" if x > 0 else "right"

    ax.annotate(
        f"{pie_labels[i]}\n({pie_data[i]}, {pie_data_pct[i]}%)",
        xy=(x, y),
        xytext=(1.3 * np.sign(x), 1.4 * y),
        horizontalalignment=ha,
        arrowprops=dict(
            arrowstyle="-",
            connectionstyle=f"angle,angleA=0,angleB={angle}"
        )
    )

pct_international = collab_country_type.loc[collab_country_type['collab_type']=='International']['%'].tolist()[0]

with st.container(border=True):
    col1, col2 = st.columns([1, 2])
    with col1:
        st.metric('International collaboration', f'{pct_international}%')
    with col2: 
        st.text('Shares of Publications by Collaboration Type')
        st.pyplot(fig)

# Top collab countries
fig, ax = plt.subplots(figsize=(6, 4))
bar_data = collab_country_count.head(5)
bar_data = bar_data.sort_values(by='EID', ascending=False)
sns.barplot(data=bar_data, y='collab_country', x='EID', 
            orient='h', order=bar_data['collab_country'].tolist(), 
            ax=ax)
ax.set_xlabel('Publication count')
ax.set_ylabel('')

n_coau_countries = collab_country_count.shape[0]

with st.container(border=True):
    col1, col2 = st.columns([1, 2])
    with col1:
        st.metric('Number of co-authoring countries', n_coau_countries)
    with col2:
        st.text('Top co-authoring countries')
        st.pyplot(fig)

