-- Step 1: the prerequisites of C7, with the number of steps (the same recursion as in the lecture).
with recursive need(req, steps) as (
    select req, 1 from prereq where cid = 'C7'
    union
    select p.req, n.steps + 1 from need n join prereq p on p.cid = n.req
)
select req, min(steps) as steps from need group by req order by steps, req;
