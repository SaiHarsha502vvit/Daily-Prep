-- The Harbour Clinic schema built in L04 and used again in L05 and L06.
create extension if not exists btree_gist;

create table site (
    site_id     int  primary key,
    name        text not null unique,
    head_doctor int  not null unique            -- every site has exactly one head; a doctor heads at most one site
);

create table room (
    site_id int not null references site on delete cascade,     -- weak entity: identified by (site, number)
    room_no int not null check (room_no > 0),
    seats   int not null default 1 check (seats > 0),
    primary key (site_id, room_no)
);

create table staff (                             -- generalisation, mapping 3: one table for the shared part
    staff_id int  primary key,
    name     text not null,
    hired    date not null,
    kind     text not null check (kind in ('doctor', 'nurse', 'admin')),
    unique (staff_id, kind)                      -- target of the composite foreign keys below
);

create table doctor (
    staff_id  int  primary key,
    kind      text not null default 'doctor' check (kind = 'doctor'),
    licence   text not null unique,
    specialty text not null,
    home_site int  not null references site,
    foreign key (staff_id, kind) references staff (staff_id, kind) on delete cascade,
    unique (staff_id, home_site)
);

create table nurse (
    staff_id int  primary key,
    kind     text not null default 'nurse' check (kind = 'nurse'),
    grade    int  not null check (grade between 1 and 5),
    foreign key (staff_id, kind) references staff (staff_id, kind) on delete cascade
);

-- the head of a site must be a doctor who works at that site; the two tables refer to each other, so the check can wait
alter table site add constraint site_head_works_here
    foreign key (head_doctor, site_id) references doctor (staff_id, home_site) deferrable initially immediate;

create table patient (
    patient_id int  generated always as identity primary key,
    name       text not null,
    born       date not null check (born <= date '2100-01-01'),
    email      text unique
);

create table drug (
    drug_code text primary key,
    name      text not null
);

create table appointment (
    appt_id    int generated always as identity primary key,
    patient_id int not null references patient,
    doctor_id  int not null,
    site_id    int not null,
    room_no    int not null,
    during     tstzrange not null check (lower_inc(during) and not upper_inc(during) and not lower_inf(during) and not upper_inf(during)),
    foreign key (doctor_id, site_id) references doctor (staff_id, home_site),    -- a doctor sees patients at the home site only
    foreign key (site_id, room_no) references room,
    exclude using gist (doctor_id with =, during with &&),
    exclude using gist (site_id with =, room_no with =, during with &&),
    exclude using gist (patient_id with =, during with &&)
);

create table prescription (                      -- the ternary relationship doctor - patient - drug
    doctor_id  int  not null references doctor (staff_id),
    patient_id int  not null references patient,
    drug_code  text not null references drug,
    issued     date not null,
    qty        int  not null check (qty > 0),
    primary key (doctor_id, patient_id, drug_code, issued)
);
