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
