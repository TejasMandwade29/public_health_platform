from sqlalchemy import create_engine, text

engine = create_engine('postgresql://postgres:postgres_secure_password_dev@localhost:5432/health_observatory')

with engine.connect() as conn:
    print('--- Record Count by Source System ---')
    res1 = conn.execute(text('SELECT source_system, COUNT(*) FROM health_metrics GROUP BY source_system'))
    for r in res1: print(r)
    
    print('\n--- Record Count by Dataset ---')
    res2 = conn.execute(text('''
        SELECT dm.dataset_name, COUNT(hm.id) 
        FROM health_metrics hm 
        JOIN dataset_metadata dm ON hm.dataset_id = dm.id 
        GROUP BY dm.dataset_name
    '''))
    for r in res2: print(r)
    
    print('\n--- Distinct Metric Count ---')
    res3 = conn.execute(text('SELECT COUNT(DISTINCT metric_name) FROM health_metrics'))
    for r in res3: print(r)
    
    print('\n--- Frequency of Metrics ---')
    res4 = conn.execute(text('SELECT metric_name, COUNT(*) as freq FROM health_metrics GROUP BY metric_name ORDER BY freq DESC'))
    for r in res4: print(r)
    
    print('\n--- Buldhana Current Ranking ---')
    res = conn.execute(text("SELECT * FROM district_rankings WHERE district_name = 'Buldhana'"))
    for r in res:
        print(dict(r._mapping))
        
    print('\n--- Buldhana Component Scores ---')
    res = conn.execute(text("SELECT * FROM component_scores WHERE district_name = 'Buldhana'"))
    for r in res:
        print(dict(r._mapping))
