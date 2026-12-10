-- t01
with recursive need(cid, req) as (select cid, req from prereq union all select n.cid, p.req from need n join prereq p on p.cid = n.req) select distinct cid, req from need;
