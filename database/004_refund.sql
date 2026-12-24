create function refund_quota(p_user uuid, p_kind text) returns void
language sql set search_path = public as $$
  update usage set count = greatest(count - 1, 0) where user_id = p_user and day = current_date and kind = p_kind;
$$;
revoke execute on function refund_quota(uuid, text) from public, anon, authenticated;
grant execute on function refund_quota(uuid, text) to service_role;
