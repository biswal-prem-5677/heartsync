create table conversations (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null default 'New chat',
  created_at timestamptz not null default now()
);
alter table conversations enable row level security;
create index on conversations (user_id, id);
-- Messages with no conversation belong to the original "Main chat".
alter table messages add column conversation_id bigint references conversations(id) on delete cascade;
create index on messages (user_id, conversation_id, id);
