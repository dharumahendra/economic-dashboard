select * from {{ silver_files(var('observation_files')) }}
