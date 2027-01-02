-- The 24-hour promise of the exact place: once an hour our own database knocks on the function, which deletes what a dead phone left.
-- It gets nothing back. Needs pg_cron and pg_net (both are on). Way back: select cron.unschedule('command-exact-sweep');
select cron.schedule('command-exact-sweep','17 * * * *',
  $$select net.http_get(url:='https://otkvebgrdiayjnqrytrn.supabase.co/functions/v1/command-feed?sweep=1')$$);
