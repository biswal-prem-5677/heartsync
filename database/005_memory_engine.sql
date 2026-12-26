alter table memories add column active boolean not null default true;  -- false once a newer fact replaces it
alter table memories add column embedding jsonb;
