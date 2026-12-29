export type SupportedLocale = "en" | "te";

export interface LandingCopy {
  nav: {
    brandSubtitle: string;
    pillars: string;
    capabilities: string;
    architecture: string;
    governance: string;
    phaseBadge: string;
  };
  hero: {
    eyebrow: string;
    titleLine1: string;
    titleAccent: string;
    teluguTagline: string;
    description: string;
    primaryCta: string;
    secondaryCta: string;
    phaseNotice: string;
    metrics: Array<{ label: string; value: string; hint: string }>;
  };
  pillars: {
    eyebrow: string;
    title: string;
    subtitle: string;
    items: Array<{
      id: "urban" | "rural" | "health";
      title: string;
      badge: string;
      description: string;
      examples: string[];
    }>;
  };
  capabilities: {
    eyebrow: string;
    title: string;
    subtitle: string;
    items: Array<{
      id: "voice" | "approval" | "privacy" | "access";
      title: string;
      description: string;
    }>;
  };
  architecture: {
    eyebrow: string;
    title: string;
    subtitle: string;
    disclaimer: string;
    stages: Array<{
      step: string;
      title: string;
      tech: string;
      status: string;
      description: string;
    }>;
  };
  governance: {
    title: string;
    body: string;
    points: string[];
  };
  footer: {
    team: string;
    category: string;
    status: string;
    copyright: string;
  };
}

export const LANDING_COPY: Record<SupportedLocale, LandingCopy> = {
  en: {
    nav: {
      brandSubtitle: "Team Thor · Voice Intelligence",
      pillars: "Civic Pillars",
      capabilities: "Principles",
      architecture: "Architecture",
      governance: "Safety",
      phaseBadge: "Phase 1 Foundation",
    },
    hero: {
      eyebrow: "Agentic AI · Voice Agent · Telugu & English",
      titleLine1: "Every Citizen Voice.",
      titleAccent: "One Civic Command.",
      teluguTagline: "ప్రజావాయిస్ 360 — ప్రజల గొంతుకకు స్పష్టమైన పరిష్కారం",
      description:
        "A voice-first, multilingual governance and community health intelligence platform designed to bridge citizens with urban, rural, and public-health authorities—built with strict human officer approval at every decision point.",
      primaryCta: "Explore 360° Civic Pillars",
      secondaryCta: "View Planned Architecture",
      phaseNotice:
        "Phase 1 Foundation Build: Core web & FastAPI architecture are live. AI voice workflows, LangGraph agents, and Supabase schemas begin in Phase 2. No live government portals are connected.",
      metrics: [
        { label: "Languages Planned", value: "EN · TE", hint: "English & Telugu voice-first" },
        { label: "Governance Domains", value: "3 Pillars", hint: "Urban, Rural & Public Health" },
        { label: "Action Safety", value: "Human-Led", hint: "Officer approval required" },
      ],
    },
    pillars: {
      eyebrow: "360° Coverage",
      title: "Connecting Citizens to the Right Authority",
      subtitle:
        "Designed in plain language so every resident—from metro wards to remote gram panchayats—can clearly understand how issues will be structured and routed.",
      items: [
        {
          id: "urban",
          title: "Urban Infrastructure",
          badge: "Municipal",
          description:
            "Structured reporting pathways planned for city utilities, sanitation, street lighting, drainage, and road safety concerns.",
          examples: ["Drinking water supply", "Streetlights & drainage", "Waste collection"],
        },
        {
          id: "rural",
          title: "Rural & Village Services",
          badge: "Panchayat",
          description:
            "Accessible voice-first intake tailored for rural citizens who prefer speaking in Telugu or English over filling complex online forms.",
          examples: ["Village road repairs", "Irrigation & borewells", "Local service access"],
        },
        {
          id: "health",
          title: "Community Health Intelligence",
          badge: "Public Health",
          description:
            "Future geospatial clustering and early-warning insights to assist public-health officers in reviewing local wellness signals.",
          examples: ["Sanitation health alerts", "Clinic access gaps", "Seasonal trend review"],
        },
      ],
    },
    capabilities: {
      eyebrow: "Core Design Principles",
      title: "Engineered for Trust, Clarity & Scale",
      subtitle:
        "An original storm-inspired command interface paired with calm, accessible layouts that work for citizens and reviewing officers alike.",
      items: [
        {
          id: "voice",
          title: "Voice-First in Telugu & English",
          description:
            "Architected for Sarvam AI speech-to-text and text-to-speech in Phase 2 so citizens can speak naturally without typing barriers.",
        },
        {
          id: "approval",
          title: "Human-Approved Governance",
          description:
            "AI agents may organize, summarize, and recommend routing—never execute official government actions without explicit human sign-off.",
        },
        {
          id: "privacy",
          title: "Strict Secret & Data Isolation",
          description:
            "Private AI and database credentials reside solely on the FastAPI backend. Frontend builds expose public configuration only.",
        },
        {
          id: "access",
          title: "Accessible Rural-Ready UX",
          description:
            "High-contrast typography, Telugu font support, keyboard navigation, responsive mobile grids, and reduced-motion respect.",
        },
      ],
    },
    architecture: {
      eyebrow: "Multi-Phase Blueprint",
      title: "Planned Multi-Agent Architecture",
      subtitle:
        "Phase 1 establishes the tested web and API foundation. Below is the modular blueprint for Phase 2 and beyond.",
      disclaimer: "Blueprint only — AI agents and external APIs are not active in Phase 1.",
      stages: [
        {
          step: "01",
          title: "Citizen Voice Layer",
          tech: "Sarvam AI STT / TTS",
          status: "Phase 2 Planned",
          description: "Captures Telugu and English speech and returns clear spoken confirmations.",
        },
        {
          step: "02",
          title: "Agent Orchestration",
          tech: "Google Gemini + LangGraph",
          status: "Phase 2 Planned",
          description: "Independently testable agents classify domain, urgency, and structured details.",
        },
        {
          step: "03",
          title: "Spatial & Memory Core",
          tech: "Supabase · PostGIS · pgvector",
          status: "Phase 2 Planned",
          description: "Stores location-aware reports and identifies recurring community patterns.",
        },
        {
          step: "04",
          title: "Human Approval Gate",
          tech: "Officer Command Console",
          status: "Phase 3 Planned",
          description: "Authorized officers verify, edit, approve, or reject every draft action.",
        },
      ],
    },
    governance: {
      title: "Transparency & Responsible AI Pledge",
      body: "PRAJAVOICE 360 is built for a national-level hackathon with real-world governance discipline. We never disguise simulated workflows as live government integrations.",
      points: [
        "Every official dispatch, notice, or record update requires explicit human officer approval.",
        "The live health indicator queries the real FastAPI /api/v1/health endpoint—never mocked data.",
        "No copyrighted Marvel logos, names, or character artwork are used in this original visual identity.",
      ],
    },
    footer: {
      team: "Built by Team Thor",
      category: "Category: Agentic AI — Voice Agent",
      status: "Phase 1 Foundation · No Live Government Integrations",
      copyright: "PRAJAVOICE 360 — Open architecture foundation for multilingual civic intelligence.",
    },
  },
  te: {
    nav: {
      brandSubtitle: "టీమ్ థోర్ · వాయిస్ ఇంటెలిజెన్స్",
      pillars: "ప్రధాన విభాగాలు",
      capabilities: "సూత్రాలు",
      architecture: "నిర్మాణం",
      governance: "భద్రత",
      phaseBadge: "దశ 1 పునాది",
    },
    hero: {
      eyebrow: "ఏజెంటిక్ AI · వాయిస్ ఏజెంట్ · తెలుగు & ఇంగ్లీష్",
      titleLine1: "ప్రతి పౌరుని గొంతుక.",
      titleAccent: "ఒకే ప్రజా కమాండ్.",
      teluguTagline: "PRAJAVOICE 360 — Urban, Rural & Public Health Intelligence",
      description:
        "పట్టణ, గ్రామీణ మరియు ప్రజారోగ్య అధికారులతో పౌరులను అనుసంధానించే బహుభాషా వాయిస్-ఫస్ట్ AI ప్లాట్‌ఫారమ్. ప్రతి ప్రభుత్వ చర్యకు తప్పనిసరిగా మానవ అధికారి ఆమోదం ఉంటుంది.",
      primaryCta: "ప్రధాన విభాగాలను చూడండి",
      secondaryCta: "ప్రణాళికాబద్ధ నిర్మాణం",
      phaseNotice:
        "దశ 1 పునాది బిల్డ్: వెబ్ మరియు FastAPI నిర్మాణం సిద్ధంగా ఉంది. AI వాయిస్ ఏజెంట్లు మరియు డేటాబేస్ దశ 2లో ప్రారంభమవుతాయి. ప్రత్యక్ష ప్రభుత్వ పోర్టల్స్ ఇంకా కనెక్ట్ కాలేదు.",
      metrics: [
        { label: "భాషల మద్దతు", value: "తెలుగు · EN", hint: "తెలుగు మరియు ఇంగ్లీష్ వాయిస్" },
        { label: "సేవా విభాగాలు", value: "3 విభాగాలు", hint: "పట్టణ, గ్రామీణ & ప్రజారోగ్యం" },
        { label: "చర్య భద్రత", value: "అధికారి ఆమోదం", hint: "మానవ పర్యవేక్షణ తప్పనిసరి" },
      ],
    },
    pillars: {
      eyebrow: "360° సమగ్ర కవరేజ్",
      title: "పౌరులను సరైన అధికారితో అనుసంధానించడం",
      subtitle:
        "నగర వార్డుల నుండి మారుమూల గ్రామ పంచాయతీల వరకు ప్రతి ఒక్కరికీ సులభంగా అర్థమయ్యేలా రూపొందించబడింది.",
      items: [
        {
          id: "urban",
          title: "పట్టణ మౌలిక సదుపాయాలు",
          badge: "మున్సిపల్",
          description:
            "నీటి సరఫరా, పారిశుధ్యం, వీధి దీపాలు, డ్రైనేజీ మరియు రహదారి సమస్యల కోసం వ్యవస్థీకృత నివేదిక విధానం.",
          examples: ["తాగునీటి సరఫరా", "వీధి దీపాలు & డ్రైనేజీ", "చెత్త సేకరణ"],
        },
        {
          id: "rural",
          title: "గ్రామీణ సేవలు",
          badge: "పంచాయతీ",
          description:
            "కష్టమైన ఫారమ్‌లు నింపే అవసరం లేకుండా తెలుగులో లేదా ఇంగ్లీష్‌లో మాట్లాడి సమస్యలను తెలిపే విధానం.",
          examples: ["గ్రామ రోడ్ల మరమ్మతులు", "సాగునీరు & బోర్‌వెల్స్", "స్థానిక సేవలు"],
        },
        {
          id: "health",
          title: "ప్రజారోగ్య మేధస్సు",
          badge: "ప్రజారోగ్యం",
          description:
            "స్థానిక ఆరోగ్య సంకేతాలను సమీక్షించేందుకు ప్రజారోగ్య అధికారులకు సహాయపడే భవిష్యత్ విశ్లేషణ.",
          examples: ["పారిశుధ్య ఆరోగ్య హెచ్చరికలు", "క్లినిక్ సేవల అంతరాలు", "సీజనల్ ట్రెండ్ సమీక్ష"],
        },
      ],
    },
    capabilities: {
      eyebrow: "ప్రధాన రూపకల్పన సూత్రాలు",
      title: "నమ్మకం, స్పష్టత & విస్తరణ కోసం నిర్మాణం",
      subtitle:
        "పౌరులకు మరియు అధికారులకు ఇద్దరికీ సులభంగా ఉండే హై-కాంట్రాస్ట్, స్పష్టమైన ఇంటర్‌ఫేస్.",
      items: [
        {
          id: "voice",
          title: "తెలుగు & ఇంగ్లీష్‌లో వాయిస్-ఫస్ట్",
          description:
            "దశ 2లో Sarvam AI STT/TTS ద్వారా టైపింగ్ అవసరం లేకుండా సహజంగా మాట్లాడే సౌకర్యం.",
        },
        {
          id: "approval",
          title: "మానవ ఆమోదంతో పాలన",
          description:
            "AI ఏజెంట్లు సమాచారాన్ని మాత్రమే సిద్ధం చేస్తాయి. అధికారి ఆమోదం లేకుండా ఏ ప్రభుత్వ చర్యా జరగదు.",
        },
        {
          id: "privacy",
          title: "కీలక భద్రత & గోప్యత",
          description:
            "ప్రైవేట్ API కీలు కేవలం FastAPI బ్యాకెండ్‌లో మాత్రమే ఉంటాయి. ఫ్రంట్‌ఎండ్‌లో పబ్లిక్ సెట్టింగ్‌లు మాత్రమే ఉంటాయి.",
        },
        {
          id: "access",
          title: "గ్రామీణ పౌరులకు అనుకూల డిజైన్",
          description:
            "స్పష్టమైన తెలుగు ఫాంట్, మొబైల్ అనుకూల లేఅవుట్, కీబోర్డ్ నావిగేషన్ మరియు తక్కువ కదలికల మద్దతు.",
        },
      ],
    },
    architecture: {
      eyebrow: "బహుళ-దశ ప్రణాళిక",
      title: "ప్రణాళికాబద్ధ మల్టీ-ఏజెంట్ నిర్మాణం",
      subtitle:
        "దశ 1లో పరీక్షించబడిన వెబ్ మరియు API పునాది సిద్ధమైంది. తదుపరి దశల ప్రణాళిక ఇది.",
      disclaimer: "ఇది ప్రణాళిక మాత్రమే — దశ 1లో AI ఏజెంట్లు ఇంకా అమలులో లేవు.",
      stages: [
        {
          step: "01",
          title: "పౌర వాయిస్ లేయర్",
          tech: "Sarvam AI STT / TTS",
          status: "దశ 2 ప్రణాళిక",
          description: "తెలుగు మరియు ఇంగ్లీష్ మాటలను గ్రహించి స్పష్టమైన వాయిస్ నిర్ధారణ అందిస్తుంది.",
        },
        {
          step: "02",
          title: "ఏజెంట్ ఆర్కెస్ట్రేషన్",
          tech: "Google Gemini + LangGraph",
          status: "దశ 2 ప్రణాళిక",
          description: "విభాగం, ప్రాధాన్యత మరియు వివరాలను స్వతంత్రంగా పరీక్షించే ఏజెంట్లు.",
        },
        {
          step: "03",
          title: "జియోస్పేషియల్ & మెమరీ",
          tech: "Supabase · PostGIS · pgvector",
          status: "దశ 2 ప్రణాళిక",
          description: "ప్రాంతం ఆధారిత నివేదికలను నిల్వ చేసి పునరావృత సమస్యలను గుర్తిస్తుంది.",
        },
        {
          step: "04",
          title: "మానవ ఆమోద గేట్",
          tech: "అధికారి కమాండ్ కన్సోల్",
          status: "దశ 3 ప్రణాళిక",
          description: "అధికారులు ప్రతి ప్రతిపాదిత చర్యను సమీక్షించి ఆమోదిస్తారు లేదా తిరస్కరిస్తారు.",
        },
      ],
    },
    governance: {
      title: "పారదర్శకత & బాధ్యతాయుత AI ప్రతిజ్ఞ",
      body: "PRAJAVOICE 360 నిజమైన పాలనా క్రమశిక్షణతో రూపొందించబడింది. అనుకరణ విధానాలను మేము ఎప్పటికీ ప్రత్యక్ష ప్రభుత్వ అనుసంధానాలుగా చెప్పము.",
      points: [
        "ప్రతి అధికారిక చర్య, నోటీసు లేదా రికార్డు మార్పుకు మానవ అధికారి ఆమోదం తప్పనిసరి.",
        "లైవ్ హెల్త్ సూచిక నిజమైన FastAPI /api/v1/health ఎండ్‌పాయింట్‌ను తనిఖీ చేస్తుంది.",
        "ఈ ఒరిజినల్ డిజైన్‌లో ఎలాంటి కాపీరైట్ మార్వెల్ లోగోలు లేదా పాత్రల చిత్రాలు ఉపయోగించలేదు.",
      ],
    },
    footer: {
      team: "టీమ్ థోర్ ద్వారా నిర్మించబడింది",
      category: "విభాగం: ఏజెంటిక్ AI — వాయిస్ ఏజెంట్",
      status: "దశ 1 పునాది · ప్రత్యక్ష ప్రభుత్వ అనుసంధానాలు లేవు",
      copyright: "PRAJAVOICE 360 — బహుభాషా ప్రజా సేవల మేధస్సు కోసం ఓపెన్ ఆర్కిటెక్చర్.",
    },
  },
};
