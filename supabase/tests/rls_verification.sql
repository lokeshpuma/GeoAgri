-- Two-user RLS verification test script for Supabase (PRD v4.0 Phase 4)
-- Run in Supabase SQL editor or psql against a test database after 0001_initial_schema.sql.

begin;

-- Simulate User A
set local role authenticated;
set local request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';

insert into plots (user_id, name, geom, area_ha, district)
values (
  '11111111-1111-1111-1111-111111111111',
  'User A Test Plot',
  ST_GeogFromText('POLYGON((76.44 12.91, 76.45 12.91, 76.45 12.92, 76.44 12.92, 76.44 12.91))'),
  1.2,
  'Hassan'
);

-- Simulate User B: must see 0 rows belonging to User A
set local request.jwt.claim.sub = '22222222-2222-2222-2222-222222222222';
do $$
declare
  leaked int;
begin
  select count(*) into leaked from plots where name = 'User A Test Plot';
  if leaked > 0 then
    raise exception 'RLS FAILURE: User B saw % plot(s) owned by User A!', leaked;
  end if;
end $$;

-- doc_chunks must not be readable by authenticated users directly
do $$
declare
  chunks int;
begin
  select count(*) into chunks from doc_chunks;
  if chunks > 0 then
    raise exception 'RLS FAILURE: authenticated user read % doc_chunks!', chunks;
  end if;
end $$;

rollback;
