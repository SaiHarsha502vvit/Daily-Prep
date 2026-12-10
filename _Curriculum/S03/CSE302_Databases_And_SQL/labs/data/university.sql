-- The running example of B3-DB: a small university, 55 rows in six tables.
-- Load it into any database:  python pgcourse.py run data/university.sql lab
-- Invented for this course; small enough to trace every query by hand.
drop table if exists exam, enrolment, prereq, student, course, professor cascade;

create table professor (
    pid    int primary key,
    name   text not null,
    dept   text not null
);
create table course (
    cid     text primary key,
    title   text not null,
    credits int  not null check (credits > 0),
    pid     int  references professor      -- NULL: nobody teaches the course yet
);
create table prereq (                      -- (cid, req): to take cid you need req first
    cid text references course,
    req text references course,
    primary key (cid, req)
);
create table student (
    sid        int primary key,
    name       text not null,
    major      text,                       -- NULL: not declared yet
    start_year int  not null
);
create table enrolment (
    sid  int  references student,
    cid  text references course,
    term text not null,                    -- '2024W' = winter semester starting 2024
    primary key (sid, cid)
);
create table exam (
    sid     int  not null,
    cid     text not null,
    attempt int  not null check (attempt > 0),
    grade   numeric(2,1),                  -- 1.0 best ... 4.0 last pass, 5.0 fail; NULL = not graded yet
    primary key (sid, cid, attempt),
    foreign key (sid, cid) references enrolment
);

insert into professor values (1,'Kern','CS'), (2,'Lund','CS'), (3,'Wu','Math'), (4,'Ilves','Math');

insert into course values
 ('C1','Programming',4,1), ('C2','Data Structures',5,1), ('C3','Databases',5,2),
 ('C4','Linear Algebra',6,3), ('C5','Analysis',6,3), ('C6','Logic',3,NULL), ('C7','Compilers',5,2);

insert into prereq values ('C2','C1'), ('C3','C2'), ('C3','C4'), ('C5','C4'), ('C7','C3'), ('C7','C6');

insert into student values
 (1,'Ines','CS',2023), (2,'Jonas','CS',2023), (3,'Kira','Math',2022), (4,'Lukas','Math',2024),
 (5,'Mara','CS',2024), (6,'Nils',NULL,2024), (7,'Olga','Physics',2022), (8,'Pavel','CS',2023);

insert into enrolment values
 (1,'C1','2023W'), (1,'C2','2024S'), (1,'C3','2024W'),
 (2,'C1','2023W'), (2,'C2','2024S'), (2,'C4','2024W'),
 (3,'C4','2022W'), (3,'C5','2023S'), (3,'C1','2023W'),
 (4,'C1','2024W'), (4,'C4','2024W'),
 (5,'C1','2024W'), (5,'C2','2025S'),
 (6,'C1','2024W'),
 (7,'C4','2022W'), (7,'C5','2023S');

insert into exam values
 (1,'C1',1,1.7), (1,'C2',1,2.3), (1,'C3',1,NULL),
 (2,'C1',1,2.3), (2,'C2',1,5.0), (2,'C2',2,3.0),
 (3,'C1',1,2.3), (3,'C4',1,1.0), (3,'C5',1,1.7),
 (4,'C1',1,5.0), (4,'C4',1,3.7),
 (5,'C1',1,1.7),
 (7,'C4',1,2.3), (7,'C5',1,1.7);
