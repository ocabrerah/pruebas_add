-- PostgreSQL. No cancela sesiones ni cambia datos.
SELECT pid,usename,state,wait_event_type,wait_event,now()-xact_start AS edad,
 pg_blocking_pids(pid) AS bloqueadores FROM pg_stat_activity
 WHERE datname=current_database() ORDER BY xact_start NULLS LAST;
SELECT relname,n_live_tup,n_dead_tup,last_autovacuum,last_analyze
 FROM pg_stat_user_tables ORDER BY n_dead_tup DESC;
SELECT application_name,state,sync_state,write_lag,flush_lag,replay_lag
 FROM pg_stat_replication;
-- Requiere pg_stat_statements preconfigurado en shared_preload_libraries:
-- SELECT query,calls,total_exec_time,mean_exec_time FROM pg_stat_statements
-- ORDER BY total_exec_time DESC LIMIT 20;
