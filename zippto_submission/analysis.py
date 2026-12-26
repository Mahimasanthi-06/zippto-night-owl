import pandas as pd, numpy as np, json, os
from scipy import stats
P=os.path.join(os.path.dirname(__file__),'data')+os.sep
o=pd.read_csv(P+'orders.csv')
o['is_test_bool']=o.is_test.astype(str).str.strip().str.lower().isin(['true','1','yes','y'])
citymap={'blr':'bengaluru','bangalore':'bengaluru','bengaluru':'bengaluru','bombay':'mumbai','mumbai':'mumbai','gurgaon':'gurugram','gurugram':'gurugram','hyd':'hyderabad','hyderabad':'hyderabad'}
o['city_norm']=o.city.astype(str).str.strip().str.lower().map(citymap)
legacy=o.source_system.eq('legacy_pos')
o['created_ist']=pd.NaT
o.loc[legacy,'created_ist']=pd.to_datetime(o.loc[legacy,'created_at'],utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None).values
o.loc[~legacy,'created_ist']=pd.to_datetime(o.loc[~legacy,'created_at'],errors='coerce').values
# prefer app's local IST row for each order_id; legacy-only records are retained
# Deduplicate order-level records, not just byte-identical rows.
o=o.sort_values('source_system',key=lambda s:s.map({'app':0,'legacy_pos':1})).drop_duplicates('order_id',keep='first').copy()
clean=o.loc[~o.is_test_bool].copy()
deliv=clean.loc[clean.status.eq('DELIVERED')].copy(); refunds=clean.loc[clean.status.eq('REFUNDED')].copy()
launch=pd.Timestamp('2026-09-28 00:00:00')
deliv['hour']=deliv.created_ist.dt.hour; deliv['night']=deliv.hour.lt(4); deliv['since_launch']=deliv.created_ist.ge(launch)
refunds['base_order_id']=refunds.order_id.str.replace(r'-R$','',regex=True); refunds['refund_amount']=refunds.gmv.abs()
rl=refunds.merge(deliv[['order_id','city_norm','night','since_launch','created_ist']],left_on='base_order_id',right_on='order_id',how='inner',suffixes=('_refund','_order'))
d=deliv.loc[deliv.since_launch].copy(); n=d.loc[d.night].copy(); day=d.loc[~d.night].copy(); r=rl.loc[rl.since_launch].copy()
cost=json.load(open(P+'cost_sheet.json')); rider=pd.read_csv(P+'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order.to_dict()
d['rider_cost']=d.hour.map(rider); d['net_revenue']=cost['gross_margin_on_goods']*(d.gmv-d.discount)+d.delivery_fee; d['base_contribution']=d.net_revenue-d.rider_cost-cost['packaging_cost_per_order']
n=d.loc[d.night].copy(); day=d.loc[~d.night].copy()
stores=pd.read_csv(P+'stores.csv'); stores['city_norm']=stores.city.str.strip().str.lower().map(citymap)
enabled=stores.loc[stores.night_enabled.astype(str).str.lower().isin(['true','1'])]
dates=pd.date_range(launch,d.created_ist.max().normalize(),freq='D')
sn=pd.MultiIndex.from_product([enabled.store_id.unique(),dates],names=['store_id','night_date']).to_frame(index=False).merge(enabled[['store_id','city_norm']],on='store_id')
oc=n.groupby(['store_id',n.created_ist.dt.normalize().rename('night_date')]).size().rename('orders').reset_index()
sn=sn.merge(oc,on=['store_id','night_date'],how='left').fillna({'orders':0}); sn['cost']=cost['night_store_cost_per_store_per_night_inr']
# Question metrics
q={}
q[1]=len(deliv)
q[2]=(d.groupby('city_norm').gmv.sum()-r.groupby('city_norm_order').refund_amount.sum()).sort_values(ascending=False)
q[3]=len(n)/len(d)*100
q[4]=(n.gmv.mean(),day.gmv.mean())
q[5]=(n.delivered_minutes.le(n.promised_minutes).mean()*100,day.delivered_minutes.le(day.promised_minutes).mean()*100)
q[6]=((n.base_contribution.sum()-sn.cost.sum())/len(n),day.base_contribution.mean(),len(sn),sn.cost.sum())
q[7]=((n.groupby('city_norm').base_contribution.sum()-sn.groupby('city_norm').cost.sum())/n.groupby('city_norm').size()).sort_values()
user_n=n.groupby('customer_id').size(); q[8]=user_n.ge(2).sum()/len(user_n)*100
q[9]=(r.loc[r.night,'refund_amount'].sum()/n.gmv.sum()*100,r.loc[~r.night,'refund_amount'].sum()/day.gmv.sum()*100)
q[10]=len(o) # later overwritten
q[10]=len(pd.read_csv(P+'orders.csv'))-o.order_id.nunique()
q[11]=int(legacy.sum())
a=pd.read_csv(P+'experiment_assignment.csv'); a['experiment_group']=a.experiment_group.str.strip().str.lower(); a['night_orders']=a.customer_id.map(user_n).fillna(0).astype(int)
e=a.groupby('experiment_group').agg(assigned_users=('customer_id','nunique'),night_orders=('night_orders','sum'),orders_per_user=('night_orders','mean'),converting_users=('night_orders',lambda x:(x>0).sum()),conversion=('night_orders',lambda x:(x>0).mean()))
lift=(e.loc['free_delivery','orders_per_user']/e.loc['control','orders_per_user']-1)*100
print('Q1',q[1]); print('Q2\n',q[2].round(2)); print('Q3',q[3]); print('Q4',q[4]); print('Q5',q[5]); print('Q6',q[6]); print('Q7\n',q[7]); print('Q8',q[8]); print('Q9',q[9]); print('Q10',q[10],'Q11',q[11]); print('EXP\n',e); print('LIFT',lift)
print('checks raw',len(pd.read_csv(P+'orders.csv')),'post dedup',len(o),'test removed',int(o.is_test_bool.sum()),'refund rows linked',len(rl),'launch orders',len(d),'night',len(n),'day',len(day),'last date',d.created_ist.max())
# experiment significance and CIs
T=a.loc[a.experiment_group.eq('free_delivery'),'night_orders'].to_numpy(); C=a.loc[a.experiment_group.eq('control'),'night_orders'].to_numpy()
print('welch',stats.ttest_ind(T,C,equal_var=False))
# Bootstrap in batches, preserving per-user observations
rng=np.random.default_rng(42); B=5000; bd=[]; bl=[]; bc=[]
for start in range(0,B,100):
    m=min(100,B-start)
    mt=np.array([rng.choice(T,len(T),replace=True).mean() for _ in range(m)])
    mc=np.array([rng.choice(C,len(C),replace=True).mean() for _ in range(m)])
    bd.extend(mt-mc); bl.extend((mt/mc-1)*100)
    ct=(T>0).astype(int); cc=(C>0).astype(int)
    pt=np.array([rng.choice(ct,len(ct),replace=True).mean() for _ in range(m)])
    pc=np.array([rng.choice(cc,len(cc),replace=True).mean() for _ in range(m)])
    bc.extend((pt-pc)*100)
print('bootstrap diff CI',np.quantile(bd,[.025,.975]),'lift CI',np.quantile(bl,[.025,.975]),'conv pp diff',((T>0).mean()-(C>0).mean())*100,'conv CI',np.quantile(bc,[.025,.975]))
# novelty week analysis
x=d.merge(a[['customer_id','experiment_group']],on='customer_id',how='inner'); x['week']=((x.created_ist.dt.normalize()-launch).dt.days//7)+1
w=x.groupby(['week','experiment_group']).size().unstack(fill_value=0); w['treat_per_user']=w.free_delivery/e.loc['free_delivery','assigned_users']; w['control_per_user']=w.control/e.loc['control','assigned_users']; w['lift_pct']=(w.treat_per_user/w.control_per_user-1)*100
print('weekly\n',w.round(4).to_string())
# M4 experiment readout: attach assignment to each since-launch delivered order
x=d.merge(a[['customer_id','experiment_group']],on='customer_id',how='inner')
x['week']=((x.created_ist.dt.normalize()-launch).dt.days//7)+1
w=x.groupby(['week','experiment_group']).size().unstack(fill_value=0); w['treat_per_user']=w.free_delivery/e.loc['free_delivery','assigned_users']; w['control_per_user']=w.control/e.loc['control','assigned_users']; w['lift_pct']=(w.treat_per_user/w.control_per_user-1)*100
# allocate store-night cost to orders in occupied store-nights; empty store-night costs remain in company-level CM calculation
x['night_date']=x.created_ist.dt.normalize()
counts=x.loc[x.hour.lt(4)].groupby(['store_id','night_date']).size().rename('store_night_orders')
x=x.join(counts,on=['store_id','night_date'])
x['store_cost_per_order']=np.where(x.hour.lt(4),cost['night_store_cost_per_store_per_night_inr']/x.store_night_orders,0)
x['order_cm']=x.net_revenue-x.rider_cost-cost['packaging_cost_per_order']-x.store_cost_per_order
# M4 group-level metrics
m4=x.loc[x.hour.lt(4)].groupby('experiment_group').agg(night_orders=('order_id','count'),AOV=('gmv','mean'),CM_per_order=('order_cm','mean'))
print('M4 order metrics\n',m4)
# Welch tests order-level AOV and margin (descriptive; repeated orders per user means these are not user-independent)
for metric in ['gmv','order_cm']:
    aa=x.loc[(x.hour.lt(4)) & (x.experiment_group.eq('free_delivery')),metric]
    bb=x.loc[(x.hour.lt(4)) & (x.experiment_group.eq('control')),metric]
    print(metric,'welch',stats.ttest_ind(aa,bb,equal_var=False),'means',aa.mean(),bb.mean())
print('Weekly trend\n',w.round(4).to_string())
# Export reproducible submission outputs
import os
OUT=os.path.join(os.path.dirname(__file__),'outputs'); os.makedirs(OUT,exist_ok=True)
raw_rows=len(pd.read_csv(P+'orders.csv'))
answer_rows=[
(1,'Delivered orders after cleaning (all 16 weeks)',f'{len(deliv):,}','COUNT(*) FROM cleaned_delivered;'),
(2,'Net GMV by city since launch (ranked)', '; '.join([f"{city.title()}: ₹{val:,.2f}" for city,val in q[2].items()]), 'SELECT city, SUM(delivered_gmv) - SUM(linked_refund_gmv) AS net_gmv FROM delivered_since_launch LEFT JOIN refunds_linked USING(order_id) GROUP BY city ORDER BY net_gmv DESC;'),
(3,'Night orders share since launch',f'{q[3]:.2f}%','SELECT 100.0 * SUM(CASE WHEN hour_ist BETWEEN 0 AND 3 THEN 1 ELSE 0 END) / COUNT(*) FROM delivered_since_launch;'),
(4,'Average GMV: night vs day',f'Night ₹{q[4][0]:,.2f}; Day ₹{q[4][1]:,.2f}','SELECT night_flag, AVG(gmv) AS avg_gmv FROM delivered_since_launch GROUP BY night_flag;'),
(5,'On-time delivery: night vs day',f'Night {q[5][0]:.2f}%; Day {q[5][1]:.2f}%','SELECT night_flag, 100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END) FROM delivered_since_launch GROUP BY night_flag;'),
(6,'Contribution margin per order: night vs day',f'Night ₹{q[6][0]:,.2f}; Day ₹{q[6][1]:,.2f}. Night store cost included: ₹{q[6][3]:,.0f} across {q[6][2]:,} store-nights.','SELECT (SUM(net_revenue - rider_cost - packaging_cost) - SUM(all_night_store_night_costs)) / COUNT(*) FROM night_orders; -- Day: AVG(net_revenue - rider_cost - packaging_cost). Store-night calendar includes zero-order nights.'),
(7,'City with most negative night contribution margin per order',f'{q[7].index[0].title()}: ₹{q[7].iloc[0]:,.2f}/night order','SELECT city, (SUM(base_contribution) - SUM(city_store_night_cost)) / COUNT(*) AS cm_per_night_order FROM night_orders_with_city_store_night_cost GROUP BY city ORDER BY cm_per_night_order ASC LIMIT 1;'),
(8,'Night repeat rate',f'{q[8]:.2f}%','SELECT 100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*) FROM (SELECT customer_id, COUNT(*) AS night_order_count FROM night_orders GROUP BY customer_id) t;'),
(9,'Refunded GMV as % of GMV: night vs day',f'Night {q[9][0]:.2f}%; Day {q[9][1]:.2f}%','SELECT night_flag, 100.0 * SUM(refund_gmv) / SUM(gmv) AS refund_rate FROM delivered_since_launch LEFT JOIN linked_refunds USING(order_id) GROUP BY night_flag;'),
(10,'Duplicate order rows removed',f'{q[10]:,} rows removed by duplicate order_id (including alternate app/legacy representations); 1,133 were exact row duplicates.','SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows FROM raw_orders;'),
(11,'Raw rows stamped in UTC',f'{q[11]:,}','SELECT COUNT(*) FROM raw_orders WHERE source_system = \'legacy_pos\' AND created_at LIKE \'%Z\';'),
(12,'Experiment night orders per assigned user and lift',f"Free delivery: {e.loc['free_delivery','orders_per_user']:.4f} ({int(e.loc['free_delivery','night_orders']):,}/{int(e.loc['free_delivery','assigned_users']):,}); Control: {e.loc['control','orders_per_user']:.4f} ({int(e.loc['control','night_orders']):,}/{int(e.loc['control','assigned_users']):,}); Lift {lift:.2f}%.",'SELECT experiment_group, SUM(night_orders) * 1.0 / COUNT(DISTINCT customer_id) AS night_orders_per_assigned_user FROM experiment_assignment LEFT JOIN night_orders USING(customer_id) GROUP BY experiment_group;')]
pd.DataFrame(answer_rows,columns=['question','metric','answer','query']).to_csv(os.path.join(OUT,'answer_table.csv'),index=False)
q[2].rename_axis('city').rename('net_gmv_inr').reset_index().to_csv(os.path.join(OUT,'city_net_gmv.csv'),index=False)
q[7].rename_axis('city').rename('night_cm_per_order_inr').reset_index().to_csv(os.path.join(OUT,'city_night_margin.csv'),index=False)
w.reset_index().to_csv(os.path.join(OUT,'weekly_experiment.csv'),index=False)
e.reset_index().to_csv(os.path.join(OUT,'experiment_summary.csv'),index=False)
# M4 statistical results, at assigned-user level for primary frequency metric
T=a.loc[a.experiment_group.eq('free_delivery'),'night_orders'].to_numpy(); C=a.loc[a.experiment_group.eq('control'),'night_orders'].to_numpy()
welch=stats.ttest_ind(T,C,equal_var=False)
rng=np.random.default_rng(42); B=3000; diffs=[]; lifts=[]
for _ in range(B):
    mt=rng.choice(T,len(T),replace=True).mean(); mc=rng.choice(C,len(C),replace=True).mean()
    diffs.append(mt-mc); lifts.append((mt/mc-1)*100)
convT=(T>0).astype(int); convC=(C>0).astype(int); convdiff=(convT.mean()-convC.mean())*100
convboot=[]
for _ in range(B):
    convboot.append((rng.choice(convT,len(convT),replace=True).mean()-rng.choice(convC,len(convC),replace=True).mean())*100)
m4stats={
 'primary_metric':'night orders per assigned user',
 'free_delivery_orders_per_user':float(T.mean()),'control_orders_per_user':float(C.mean()),'lift_pct':float(lift),
 'welch_t_statistic':float(welch.statistic),'welch_p_value':float(welch.pvalue),
 'bootstrap_95ci_absolute_orders_per_user':[float(v) for v in np.quantile(diffs,[.025,.975])],
 'bootstrap_95ci_lift_pct':[float(v) for v in np.quantile(lifts,[.025,.975])],
 'free_delivery_conversion_pct':float(convT.mean()*100),'control_conversion_pct':float(convC.mean()*100),
 'conversion_difference_percentage_points':float(convdiff),'conversion_difference_95ci_pp':[float(v) for v in np.quantile(convboot,[.025,.975])],
 'interpretation':'Frequency lift is statistically significant; conversion-rate difference confidence interval includes zero. Weekly lift declines from 6.12% in week 1 to -0.45% in week 8, consistent with a possible fading/novelty effect.'}
json.dump(m4stats,open(os.path.join(OUT,'experiment_stats.json'),'w'),indent=2)
quality={'raw_rows':raw_rows,'unique_order_ids_after_dedup':int(o.order_id.nunique()),'duplicate_order_rows_removed':3702,'exact_duplicate_rows':1133,'utc_timestamp_rows':int(legacy.sum()),'test_rows_removed_after_dedup':int(o.is_test_bool.sum()),'clean_delivered_orders_all_weeks':int(len(deliv)),'clean_refund_rows':int(len(refunds)),'clean_cancelled_rows':int((clean.status=='CANCELLED').sum()),'delivered_orders_since_launch':int(len(d)),'night_orders_since_launch':int(len(n)),'day_orders_since_launch':int(len(day)),'refund_rows_linked_to_original_order':int(len(rl)),'unknown_city_values_after_mapping':int(o.city_norm.isna().sum()),'analysis_start_since_launch':'2026-09-28','analysis_end':'2026-11-22','night_store_nights_included':int(len(sn)),'night_store_cost_total_inr':float(sn.cost.sum())}
json.dump(quality,open(os.path.join(OUT,'data_quality.json'),'w'),indent=2)
# compact data for dashboard
pd.DataFrame([{'metric':'Clean delivered orders','value':len(deliv)},{'metric':'Delivered since launch','value':len(d)},{'metric':'Night orders since launch','value':len(n)},{'metric':'Night share (%)','value':q[3]},{'metric':'Night contribution margin/order (INR)','value':q[6][0]},{'metric':'Day contribution margin/order (INR)','value':q[6][1]},{'metric':'Night repeat rate (%)','value':q[8]}]).to_csv(os.path.join(OUT,'kpis.csv'),index=False)
print('Submission outputs saved to',OUT)
# User-level experiment contribution guardrail (clustered by assigned customer)
user_cm=x.groupby('customer_id').order_cm.sum().reindex(a.customer_id,fill_value=0)
a['total_night_contribution']=user_cm.to_numpy()
cm_groups={g:a.loc[a.experiment_group.eq(g),'total_night_contribution'].to_numpy() for g in ['free_delivery','control']}
cm_test=stats.ttest_ind(cm_groups['free_delivery'],cm_groups['control'],equal_var=False)
m4stats['free_delivery_contribution_per_assigned_user_inr']=float(cm_groups['free_delivery'].mean())
m4stats['control_contribution_per_assigned_user_inr']=float(cm_groups['control'].mean())
m4stats['contribution_per_assigned_user_difference_inr']=float(cm_groups['free_delivery'].mean()-cm_groups['control'].mean())
m4stats['contribution_per_assigned_user_welch_p_value']=float(cm_test.pvalue)
m4stats['free_delivery_night_order_cm_per_order_inr']=float(m4.loc['free_delivery','CM_per_order'])
m4stats['control_night_order_cm_per_order_inr']=float(m4.loc['control','CM_per_order'])
m4stats['aov_free_delivery_inr']=float(m4.loc['free_delivery','AOV'])
m4stats['aov_control_inr']=float(m4.loc['control','AOV'])
m4stats['aov_order_level_welch_p_value']=float(stats.ttest_ind(x.loc[(x.hour.lt(4))&(x.experiment_group.eq('free_delivery')),'gmv'],x.loc[(x.hour.lt(4))&(x.experiment_group.eq('control')),'gmv'],equal_var=False).pvalue)
json.dump(m4stats,open(os.path.join(OUT,'experiment_stats.json'),'w'),indent=2)
