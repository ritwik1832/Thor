-- ============================================================================
-- PRAJAVOICE 360 — Synthetic Development Seed Data ONLY
-- ============================================================================
-- WARNING: Every jurisdiction polygon below is a SYNTHETIC bounding box for
-- local PostGIS testing. These are NOT official government boundaries.
-- ============================================================================

INSERT INTO public.jurisdiction_boundaries (
    code, name_en, name_te, classification, level, department_id, geom, is_synthetic, source_note
)
VALUES
    (
        'SYN-URBAN-WARD-01',
        'Synthetic Demo Urban Ward 01',
        'సింథటిక్ డెమో పట్టణ వార్డు 01',
        'urban',
        'ward',
        (SELECT id FROM public.departments WHERE code = 10),
        extensions.ST_Multi(
            extensions.ST_SetSRID(
                extensions.ST_MakeEnvelope(78.4000, 17.3500, 78.4500, 17.4000),
                4326
            )
        ),
        true,
        'SYNTHETIC rectangular test polygon near Hyderabad coordinates — NOT an official ward boundary.'
    ),
    (
        'SYN-RURAL-GP-01',
        'Synthetic Demo Gram Panchayat 01',
        'సింథటిక్ డెమో గ్రామ పంచాయతీ 01',
        'rural',
        'gram_panchayat',
        (SELECT id FROM public.departments WHERE code = 12),
        extensions.ST_Multi(
            extensions.ST_SetSRID(
                extensions.ST_MakeEnvelope(78.5500, 17.2000, 78.6200, 17.2700),
                4326
            )
        ),
        true,
        'SYNTHETIC rectangular test polygon — NOT an official gram panchayat boundary.'
    ),
    (
        'SYN-HEALTH-ZONE-01',
        'Synthetic Demo Health Zone 01',
        'సింథటిక్ డెమో ఆరోగ్య జోన్ 01',
        'mixed',
        'health_zone',
        (SELECT id FROM public.departments WHERE code = 25),
        extensions.ST_Multi(
            extensions.ST_SetSRID(
                extensions.ST_MakeEnvelope(78.3800, 17.1800, 78.6500, 17.4200),
                4326
            )
        ),
        true,
        'SYNTHETIC rectangular health-zone test polygon — NOT an official boundary.'
    )
ON CONFLICT (code) DO UPDATE SET
    geom = EXCLUDED.geom,
    is_synthetic = true,
    source_note = EXCLUDED.source_note;

INSERT INTO public.knowledge_documents (
    code, department_id, title_en, title_te, document_type, language,
    source_authority, verification_status
)
VALUES (
    'DOC-SYN-SOP-001',
    (SELECT id FROM public.departments WHERE code = 10),
    'Synthetic Demo Grievance Handling SOP',
    'సింథటిక్ డెమో ఫిర్యాదుల పరిష్కార విధానం',
    'sop',
    'bilingual',
    'PRAJAVOICE 360 Development Seed (Synthetic)',
    'synthetic_demo'
)
ON CONFLICT (code) DO NOTHING;

INSERT INTO public.document_chunks (
    document_id, chunk_index, content, language, token_count, embedding_status
)
VALUES (
    (SELECT id FROM public.knowledge_documents WHERE code = 'DOC-SYN-SOP-001'),
    0,
    'Synthetic demonstration chunk: All AI-recommended work orders require explicit human officer approval before official issuance.',
    'en',
    18,
    'pending_model_selection'
)
ON CONFLICT (document_id, chunk_index) DO NOTHING;
