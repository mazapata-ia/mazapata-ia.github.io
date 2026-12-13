-- Comentarios públicos de Ofrenda (Supabase).
-- Pegar completo en Supabase > SQL Editor > New query > Run. Se puede correr más de una vez.

create table if not exists public.comentarios (
  id uuid primary key default gen_random_uuid(),
  escrito text not null check (char_length(escrito) between 1 and 120),
  nombre text check (nombre is null or char_length(nombre) <= 60),
  texto text not null check (char_length(btrim(texto)) between 1 and 1200),
  creado timestamptz not null default now(),
  clave_borrado uuid not null default gen_random_uuid()
);
create index if not exists comentarios_escrito_idx on public.comentarios (escrito, creado);

alter table public.comentarios enable row level security;

-- Cualquiera puede leer los comentarios, pero nunca la clave de borrado.
revoke all on public.comentarios from anon, authenticated;
grant select (id, escrito, nombre, texto, creado) on public.comentarios to anon, authenticated;
drop policy if exists "leer comentarios" on public.comentarios;
create policy "leer comentarios" on public.comentarios for select to anon, authenticated using (true);

-- Crear: devuelve la clave de borrado solo a quien escribe (queda guardada en su navegador).
create or replace function public.crear_comentario(p_escrito text, p_nombre text, p_texto text)
returns table (id uuid, clave uuid, creado timestamptz)
language plpgsql security definer set search_path = public as $$
begin
  -- freno básico contra spam: máximo 5 comentarios por minuto en cada escrito
  if (select count(*) from comentarios c where c.escrito = p_escrito and c.creado > now() - interval '1 minute') >= 5 then
    raise exception 'Demasiados comentarios seguidos. Intenta en un momento.';
  end if;
  return query
    insert into comentarios (escrito, nombre, texto)
    values (btrim(p_escrito), nullif(btrim(coalesce(p_nombre, '')), ''), btrim(p_texto))
    returning comentarios.id, comentarios.clave_borrado, comentarios.creado;
end $$;

-- Borrar: solo con la clave que recibió quien escribió el comentario.
create or replace function public.borrar_comentario(p_id uuid, p_clave uuid)
returns boolean
language plpgsql security definer set search_path = public as $$
declare n int;
begin
  delete from comentarios c where c.id = p_id and c.clave_borrado = p_clave;
  get diagnostics n = row_count;
  return n > 0;
end $$;

revoke all on function public.crear_comentario(text, text, text) from public;
revoke all on function public.borrar_comentario(uuid, uuid) from public;
grant execute on function public.crear_comentario(text, text, text) to anon, authenticated;
grant execute on function public.borrar_comentario(uuid, uuid) to anon, authenticated;

-- ============================================================
-- Comentar con la cuenta de Google (el nombre sale de la cuenta).
-- Correr DESPUÉS de activar Google en Authentication > Providers.
-- ============================================================
alter table public.comentarios add column if not exists user_id uuid references auth.users(id) on delete cascade;
create index if not exists comentarios_user_idx on public.comentarios (user_id);
grant select (user_id) on public.comentarios to anon, authenticated;

-- Publicar: el nombre lo pone la base de datos desde la cuenta de Google, no el navegador.
create or replace function public.comentar(p_escrito text, p_texto text)
returns table (id uuid, nombre text, creado timestamptz)
language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid(); v_nombre text;
begin
  if v_uid is null then
    raise exception 'Entra con tu cuenta de Google para comentar.';
  end if;
  select left(btrim(coalesce(u.raw_user_meta_data->>'full_name', u.raw_user_meta_data->>'name', '')), 60)
    into v_nombre from auth.users u where u.id = v_uid;
  if coalesce(v_nombre, '') = '' then
    raise exception 'Tu cuenta de Google no tiene un nombre visible.';
  end if;
  if (select count(*) from comentarios c where c.escrito = p_escrito and c.creado > now() - interval '1 minute') >= 5
     or (select count(*) from comentarios c where c.user_id = v_uid and c.creado > now() - interval '1 minute') >= 3 then
    raise exception 'Demasiados comentarios seguidos. Intenta en un momento.';
  end if;
  return query
    insert into comentarios (escrito, nombre, texto, user_id)
    values (btrim(p_escrito), v_nombre, btrim(p_texto), v_uid)
    returning comentarios.id, comentarios.nombre, comentarios.creado;
end $$;

-- Borrar: solo quien escribió el comentario, desde cualquier dispositivo en que entre con su cuenta.
create or replace function public.borrar_mi_comentario(p_id uuid)
returns boolean
language plpgsql security definer set search_path = public as $$
declare n int;
begin
  delete from comentarios c where c.id = p_id and auth.uid() is not null and c.user_id = auth.uid();
  get diagnostics n = row_count;
  return n > 0;
end $$;

revoke all on function public.comentar(text, text) from public, anon;
revoke all on function public.borrar_mi_comentario(uuid) from public, anon;
grant execute on function public.comentar(text, text) to authenticated;
grant execute on function public.borrar_mi_comentario(uuid) to authenticated;

-- Ya no se puede publicar sin cuenta. Los comentarios anteriores se pueden seguir borrando con su clave.
revoke execute on function public.crear_comentario(text, text, text) from anon, authenticated;
