-- ============================================================================
-- PRAJAVOICE 360 — Phase 2 Migration 0005: Reference Departments & Services
-- ============================================================================
-- Idempotent seed of official-code reference departments (10, 12, 25) and
-- initial service categories.
--
-- IMPORTANT: Service-to-department mappings are explicitly marked as
-- `provisional` until formally verified with department authorities.
-- Synthetic jurisdiction boundary polygons are NOT in migrations; they live
-- strictly in `infra/supabase/seeds/001_synthetic_test_data.sql`.
-- ============================================================================

INSERT INTO public.departments (code, slug, name_en, name_te, description_en, description_te, is_provisional)
VALUES
    (
        10,
        'maud',
        'Municipal Administration & Urban Development',
        'పురపాలక పరిపాలన మరియు పట్టణాభివృద్ధి శాఖ',
        'Urban civic services including municipal sanitation, drainage, lighting, roads, and water supply.',
        'పట్టణ పారిశుధ్యం, డ్రైనేజీ, వీధి దీపాలు, రోడ్లు మరియు తాగునీటి సరఫరా సేవలు.',
        false
    ),
    (
        12,
        'prrd',
        'Panchayat Raj & Rural Development',
        'పంచాయతీ రాజ్ మరియు గ్రామీణాభివృద్ధి శాఖ',
        'Rural governance services across gram panchayats and mandals including local roads, water, and sanitation.',
        'గ్రామ పంచాయతీలు మరియు మండలాల్లో రోడ్లు, నీరు మరియు పారిశుధ్య సేవలు.',
        false
    ),
    (
        25,
        'hmfw',
        'Health, Medical & Family Welfare',
        'ఆరోగ్యం, వైద్య మరియు కుటుంబ సంక్షేమ శాఖ',
        'Public-health intelligence, vector/sanitation risk inspections, and community health response coordination.',
        'ప్రజారోగ్య పర్యవేక్షణ, పారిశుధ్య ఆరోగ్య తనిఖీలు మరియు సామాజిక ఆరోగ్య సమన్వయం.',
        false
    )
ON CONFLICT (code) DO UPDATE SET
    slug = EXCLUDED.slug,
    name_en = EXCLUDED.name_en,
    name_te = EXCLUDED.name_te,
    description_en = EXCLUDED.description_en,
    description_te = EXCLUDED.description_te,
    is_provisional = EXCLUDED.is_provisional;

-- Provisional service-to-department mappings (clearly flagged as `provisional`)
INSERT INTO public.service_catalog (
    code, slug, name_en, name_te, description_en, description_te,
    default_department_id, domain_type, default_priority, mapping_status
)
VALUES
    (
        'SVC-GARBAGE',
        'garbage-collection',
        'Garbage collection',
        'చెత్త సేకరణ',
        'Solid waste pickup delays, overflowing bins, and illegal dumping reports.',
        'చెత్త సేకరణ ఆలస్యం, నిండిన డబ్బాలు మరియు బహిరంగ చెత్త పారవేయడం.',
        (SELECT id FROM public.departments WHERE code = 10),
        'cross_cutting',
        'medium',
        'provisional'
    ),
    (
        'SVC-DRAINAGE',
        'drainage',
        'Drainage',
        'డ్రైనేజీ',
        'Blocked storm drains, overflowing roadside drains, and desilting requests.',
        'మూసుకుపోయిన డ్రైనేజీలు, ఓవర్‌ఫ్లో మరియు శుభ్రపరిచే అభ్యర్థనలు.',
        (SELECT id FROM public.departments WHERE code = 10),
        'cross_cutting',
        'high',
        'provisional'
    ),
    (
        'SVC-SEWAGE',
        'sewage',
        'Sewage',
        'మురుగునీరు',
        'Sewage pipeline leaks, manhole overflows, and underground drainage failures.',
        'మురుగునీటి పైప్‌లైన్ లీకులు మరియు మ్యాన్‌హోల్ ఓవర్‌ఫ్లో సమస్యలు.',
        (SELECT id FROM public.departments WHERE code = 10),
        'urban',
        'high',
        'provisional'
    ),
    (
        'SVC-ROAD',
        'road-damage',
        'Road damage',
        'రోడ్ల నష్టం',
        'Potholes, washed-out surfaces, broken footpaths, and hazardous road conditions.',
        'గుంతలు, దెబ్బతిన్న రోడ్లు మరియు ప్రయాణ భద్రతా సమస్యలు.',
        (SELECT id FROM public.departments WHERE code = 12),
        'cross_cutting',
        'medium',
        'provisional'
    ),
    (
        'SVC-LIGHT',
        'streetlights',
        'Streetlights',
        'వీధి దీపాలు',
        'Non-functional streetlights, flickering poles, and dark public junctions.',
        'పని చేయని వీధి దీపాలు మరియు చీకటిగా ఉన్న వీధులు.',
        (SELECT id FROM public.departments WHERE code = 10),
        'cross_cutting',
        'medium',
        'provisional'
    ),
    (
        'SVC-WATER',
        'drinking-water',
        'Drinking water',
        'తాగునీరు',
        'Water supply disruption, low pressure, pipeline leakage, or quality concerns.',
        'తాగునీటి సరఫరా అంతరాయం, లీకేజీలు లేదా నీటి నాణ్యత సమస్యలు.',
        (SELECT id FROM public.departments WHERE code = 12),
        'cross_cutting',
        'high',
        'provisional'
    ),
    (
        'SVC-STAGNANT',
        'stagnant-water',
        'Stagnant water',
        'నిల్వ ఉన్న నీరు',
        'Waterlogging creating mosquito-breeding or public-health exposure risks.',
        'దోమల వ్యాప్తి మరియు ఆరోగ్య ప్రమాదాలకు కారణమయ్యే నిల్వ నీరు.',
        (SELECT id FROM public.departments WHERE code = 25),
        'public_health',
        'high',
        'provisional'
    ),
    (
        'SVC-SANITATION',
        'sanitation',
        'Sanitation',
        'పారిశుధ్యం',
        'Public toilet upkeep, community hygiene concerns, and open-waste hazards.',
        'ప్రజా మరుగుదొడ్ల నిర్వహణ మరియు పరిసరాల పరిశుభ్రత సమస్యలు.',
        (SELECT id FROM public.departments WHERE code = 10),
        'cross_cutting',
        'medium',
        'provisional'
    ),
    (
        'SVC-HEALTH-INSP',
        'public-health-inspection',
        'Public health inspection',
        'ప్రజారోగ్య తనిఖీ',
        'Request for human public-health officer inspection of suspected sanitation or vector risks.',
        'పారిశుధ్య లేదా వ్యాధి వ్యాప్తి ప్రమాదాలపై ప్రజారోగ్య అధికారి తనిఖీ అభ్యర్థన.',
        (SELECT id FROM public.departments WHERE code = 25),
        'public_health',
        'high',
        'provisional'
    )
ON CONFLICT (code) DO UPDATE SET
    slug = EXCLUDED.slug,
    name_en = EXCLUDED.name_en,
    name_te = EXCLUDED.name_te,
    description_en = EXCLUDED.description_en,
    description_te = EXCLUDED.description_te,
    default_department_id = EXCLUDED.default_department_id,
    domain_type = EXCLUDED.domain_type,
    default_priority = EXCLUDED.default_priority,
    mapping_status = EXCLUDED.mapping_status;
