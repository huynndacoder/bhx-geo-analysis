"""Copy aggregate outputs only; never publish store coordinates or raw snapshots."""
from pathlib import Path
from shutil import copy2
P=Path(__file__).resolve().parent; O=P/'outputs'; F=P/'figures'; R=P.parent.parent/'results'
FILES=['audit.json','data_flow.csv','numeric_profile.csv','raw_checkpoint_counts.csv','raster_raw_counts.csv','osm_eda.json','osm_raw_tags.csv','ward_summary.csv','unknown_routes.csv','rq2_scope_population.csv','example_scenarios.csv','scenario_verification.csv','benchmark_results.csv','benchmark_summary.csv','benchmark_all_wards.csv','marginal_gain.csv','threshold_sensitivity.csv','snap_sensitivity.csv','ranking_stability.csv','threshold_ward_ranks.csv','distance_comparison.csv','data_dictionary.csv']
for f in FILES:copy2(O/f,R/f)
for f in ['eda_population.png','eda_network.png','analysis_pipeline.png']:copy2(F/f,R/f)
copy2(P.parent/'runs/edge_v1/scenario_summary.csv',R/'citywide_regression.csv')

copy2(P.parent/'runs/edge_v1/input_manifest.json',R/'input_manifest.json')
