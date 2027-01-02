create table bonds (
  user_id uuid not null references auth.users(id) on delete cascade,
  who text not null,
  turns int not null default 1,
  days int not null default 1,
  last_day date not null default current_date,
  primary key (user_id, who)
);
alter table bonds enable row level security;
create function grow_bond(p_user uuid, p_who text) returns void
language sql set search_path = public as $$
  insert into bonds (user_id, who) values (p_user, p_who)
  on conflict (user_id, who) do update set turns = bonds.turns + 1,
    days = bonds.days + (bonds.last_day < current_date)::int, last_day = current_date;
$$;
revoke execute on function grow_bond(uuid, text) from public, anon, authenticated;
grant execute on function grow_bond(uuid, text) to service_role;
