import streamlit as st
import pandas as pd, json, os
import plotly.express as px

st.set_page_config(page_title='Zippto Night Owl | Business Dashboard',page_icon='🌙',layout='wide')
BASE=os.path.dirname(__file__); OUT=os.path.join(BASE,'outputs')

def load_csv(name): return pd.read_csv(os.path.join(OUT,name))
answers=load_csv('answer_table.csv'); kpis=load_csv('kpis.csv'); cities=load_csv('city_net_gmv.csv'); margins=load_csv('city_night_margin.csv'); weekly=load_csv('weekly_experiment.csv'); exp=load_csv('experiment_summary.csv'); quality=json.load(open(os.path.join(OUT,'data_quality.json'))); stats=json.load(open(os.path.join(OUT,'experiment_stats.json')))

st.title('🌙 Zippto Night Owl')
st.caption('Are late-night orders making or losing money? | Analysis window: 28 Sep–22 Nov 2026 (IST)')
# Key cards
cols=st.columns(4)
for col,metric in zip(cols,['Clean delivered orders','Night share (%)','Night contribution margin/order (INR)','Day contribution margin/order (INR)']):
    val=float(kpis.loc[kpis.metric.eq(metric),'value'].iloc[0]); col.metric(metric, f'{val:,.2f}' if 'INR' in metric or '%' in metric else f'{val:,.0f}')

st.subheader('Executive finding')
st.error('Night orders have negative contribution margin: ₹-21.52 per order, versus ₹97.17 for day orders. Night operations need targeted changes before expansion.')
left,right=st.columns(2)
with left:
    st.markdown('**Net GMV by city since launch**')
    st.plotly_chart(px.bar(cities.sort_values('net_gmv_inr',ascending=True),x='net_gmv_inr',y='city',orientation='h',labels={'net_gmv_inr':'Net GMV (₹)','city':'City'}),use_container_width=True)
with right:
    st.markdown('**Night contribution margin per order by city**')
    st.plotly_chart(px.bar(margins.sort_values('night_cm_per_order_inr'),x='night_cm_per_order_inr',y='city',orientation='h',labels={'night_cm_per_order_inr':'CM per night order (₹)','city':'City'}),use_container_width=True)

st.subheader('Night vs day operating metrics')
answers.loc[answers.question.isin([3,4,5,6,8,9]),['metric','answer']]
st.dataframe(answers.loc[answers.question.isin([3,4,5,6,8,9]),['metric','answer']],hide_index=True,use_container_width=True)

st.subheader('Free-delivery experiment')
cols=st.columns(3)
cols[0].metric('Free-delivery orders / assigned user',f"{stats['free_delivery_orders_per_user']:.4f}")
cols[1].metric('Control orders / assigned user',f"{stats['control_orders_per_user']:.4f}")
cols[2].metric('Frequency lift',f"+{stats['lift_pct']:.2f}%")
st.write(f"Welch test p-value: **{stats['welch_p_value']:.3g}**. Bootstrap 95% CI for lift: **{stats['bootstrap_95ci_lift_pct'][0]:.2f}% to {stats['bootstrap_95ci_lift_pct'][1]:.2f}%**.")
st.plotly_chart(px.line(weekly,x='week',y='lift_pct',markers=True,labels={'week':'Week since launch','lift_pct':'Free-delivery lift (%)'},title='Weekly night-order frequency lift'),use_container_width=True)
st.caption('Weekly lift tapers over time; week 8 is -0.45%, suggesting the initial treatment effect may not persist.')

st.subheader('All 12 business questions')
st.dataframe(answers[['question','metric','answer','query']],hide_index=True,use_container_width=True)
with st.expander('Data quality and methodology'):
    st.json(quality)
    st.write('Night = 00:00–03:59 IST. Since launch = 28 Sep 2026. UTC legacy timestamps were converted to IST; duplicate order IDs were collapsed preferring the app-local representation; test rows excluded; refund rows linked to original delivered orders.')
    st.write('Contribution margin = 22% × (GMV − discount) + delivery fee − rider cost − ₹7 packaging − night store cost. Night store cost includes all 16 night-enabled stores for each of 56 nights, including zero-order store-nights.')
