create table reports (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  who text not null,
  content text not null,
  created_at timestamptz not null default now()
);
alter table reports enable row level security;
