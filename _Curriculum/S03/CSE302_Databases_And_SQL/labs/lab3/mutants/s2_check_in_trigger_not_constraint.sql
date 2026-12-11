-- Lab 3, Part B: reference schema for the Tidewater Bikes requirement.
create extension if not exists btree_gist;

create table station (
    station_id int  primary key,
    name       text not null unique,
    capacity   int  not null check (capacity > 0)
);

create table dock (                                   -- weak entity: a dock is identified by its station and its number
    station_id int not null references station on delete cascade,
    dock_no    int not null check (dock_no >= 1),
    primary key (station_id, dock_no)
);

create table bike (
    bike_id    int  primary key,
    model      text not null,
    station_id int,
    dock_no    int,
    check ((station_id is null) = (dock_no is null)),             -- parked (both set) or on the street (both empty)
    foreign key (station_id, dock_no) references dock (station_id, dock_no),
    unique (station_id, dock_no)                                  -- a dock holds at most one bike; NULL pairs do not collide
);

create table member (
    member_id int  primary key,
    email     text not null,
    phone     text unique                                         -- several members may have no phone: NULLs are distinct
);
create unique index member_email_ci on member (lower(email));

create table subscription (
    sub_id    int  primary key,
    member_id int  not null references member,
    plan      text not null check (plan in ('day', 'month', 'year')),
    active    boolean not null default true
);
create unique index one_active_subscription on subscription (member_id) where active;

create table rental (
    rental_id  int primary key,
    member_id  int not null references member,
    bike_id    int not null references bike,
    during     tstzrange not null check (lower_inc(during) and not upper_inc(during) and not lower_inf(during) and not upper_inf(during)),
    fare_cents int check (fare_cents >= 0),
    exclude using gist (member_id with =, during with &&)
);

create table repair (
    repair_id int  primary key,
    bike_id   int  not null references bike,
    opened    date not null,
    closed    date,
    check (closed is null or closed >= opened)
);

create function rental_no_overlap() returns trigger language plpgsql as $$
begin
    if exists (select 1 from rental where bike_id = new.bike_id and during && new.during) then
        raise exception 'bike already rented' using errcode = '23P01';
    end if;
    return new;
end $$;
create trigger rental_no_overlap before insert on rental for each row execute function rental_no_overlap();
