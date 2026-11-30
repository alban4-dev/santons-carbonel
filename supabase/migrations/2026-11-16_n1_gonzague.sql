-- Nouveaux catalogues : Carbonel N°1, santons et bâtiments Gonzague (série 7 cm).
-- À exécuter une fois dans Supabase (projet des santons) : SQL Editor > New query > Run.
-- Ré-exécutable. Nécessite 2026-11-13_catalogues.sql (déjà fait).

alter table public.listes drop constraint if exists listes_catalogues_check;
alter table public.listes add constraint listes_catalogues_check check (catalogues is null or (
  cardinality(catalogues) between 1 and 12
  and catalogues <@ array['santons', 'decor', 'santons_n1', 'santons_n3', 'santons_escoffier', 'escoffier',
                          'santons_gonzague', 'gonzague', 'autres']));

-- santons inconnus : en taille N°1, et de marque Gonzague
alter table public.modeles_famille drop constraint if exists modeles_famille_section_check;
alter table public.modeles_famille add constraint modeles_famille_section_check
  check (section in ('santons', 'santons_n1', 'santons_n3', 'santons_escoffier', 'escoffier', 'decor', 'santons_gonzague', 'gonzague'));
alter table public.modeles_famille drop constraint if exists modeles_famille_marque_check;
alter table public.modeles_famille add constraint modeles_famille_marque_check
  check (marque in ('Carbonel', 'Escoffier', 'Gonzague', 'Autre'));
