alter table messages add column user_id uuid references auth.users(id) on delete cascade;
alter table memories add column user_id uuid references auth.users(id) on delete cascade;
create index on messages (user_id, id);
create index on memories (user_id, id);
