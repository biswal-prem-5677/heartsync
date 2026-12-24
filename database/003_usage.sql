create table usage (
  user_id uuid not null references auth.users(id) on delete cascade,
  day date not null default current_date,
  kind text not null,
  count int not null default 1,
  primary key (user_id, day, kind)
);
alter table usage enable row level security;

-- Counts one use and returns false once the daily limit is reached.
create function use_quota(p_user uuid, p_kind text, p_limit int) returns boolean
language plpgsql set search_path = public as $$
begin
  if p_limit <= 0 then return false; end if;
  insert into usage (user_id, kind) values (p_user, p_kind)
  on conflict (user_id, day, kind) do update set count = usage.count + 1 where usage.count < p_limit;
  return found;
end $$;
revoke execute on function use_quota(uuid, text, int) from public, anon, authenticated;
grant execute on function use_quota(uuid, text, int) to service_role;
