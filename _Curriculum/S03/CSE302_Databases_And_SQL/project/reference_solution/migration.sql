-- Expand and contract: customers get a segment ('student' for e-mails of @uni.example, otherwise 'standard').
-- Runs as the database owner. The backfill commits in batches. ALTER TABLE still takes locks and may wait.

-- 1. expand: a nullable column is only a catalogue change; new rows are covered at once by a trigger
alter table customer add column segment text;
create function customer_set_segment() returns trigger language plpgsql as $$
begin
    if new.segment is null then
        new.segment := case when new.email like '%@uni.example' then 'student' else 'standard' end;
    end if;
    return new;
end $$;
create trigger customer_segment_before_insert before insert on customer for each row execute function customer_set_segment();

-- 2. backfill in batches of 5000 rows, one transaction each (psql runs this DO block outside a transaction block)
do $$
declare n int;
begin
    loop
        update customer set segment = case when email like '%@uni.example' then 'student' else 'standard' end
        where id in (select id from customer where segment is null order by id limit 5000);
        get diagnostics n = row_count;
        exit when n = 0;
        commit;
    end loop;
end $$;

-- 3. contract: constraints are added without a long scan under a strong lock (NOT VALID, then VALIDATE)
alter table customer add constraint customer_segment_known check (segment in ('standard', 'student')) not valid;
alter table customer validate constraint customer_segment_known;
alter table customer add constraint customer_segment_present check (segment is not null) not valid;
alter table customer validate constraint customer_segment_present;
alter table customer alter column segment set not null;           -- uses the validated check: no scan
alter table customer drop constraint customer_segment_present;

create view v_customer_segment as select id as customer_id, segment from customer;
grant select on v_customer_segment to ticket_app;
