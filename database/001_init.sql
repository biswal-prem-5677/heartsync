create table messages (
  id bigint generated always as identity primary key,
  role text not null check (role in ('user', 'companion')),
  channel text not null default 'text' check (channel in ('text', 'voice')),
  content text not null,
  created_at timestamptz not null default now()
);

create table memories (
  id bigint generated always as identity primary key,
  content text not null,
  source_message_id bigint references messages(id) on delete cascade,
  created_at timestamptz not null default now()
);

-- RLS on with no policies: only the backend's secret key can read or write.
alter table messages enable row level security;
alter table memories enable row level security;
