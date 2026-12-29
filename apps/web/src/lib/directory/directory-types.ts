export type DirectoryCategory =
  | "municipal"
  | "panchayat"
  | "health"
  | "water_supply"
  | "electricity"
  | "police_emergency"
  | "district_admin"
  | "rural_development";

export type VerificationStatus =
  | "verified_public_helpline"
  | "admin_verified"
  | "demo_placeholder"
  | "unverified"
  | "pending_entry";

export interface DirectoryContact {
  id: string;
  category: DirectoryCategory;
  office_name: string;
  office_name_te?: string;
  district: string;
  mandal: string;
  village_or_ward: string;
  address: string;
  working_hours: string;
  phone: string;
  verification_status: VerificationStatus;
  source_note: string;
  is_national_helpline?: boolean;
  is_demo?: boolean;
  updated_at: string;
}

export const DIRECTORY_CATEGORIES: ReadonlyArray<{
  id: DirectoryCategory;
  labelEn: string;
  labelTe: string;
}> = [
  { id: "police_emergency", labelEn: "Police & Emergency", labelTe: "పోలీస్ & అత్యవసర సేవలు" },
  { id: "health", labelEn: "Health & Hospitals", labelTe: "ఆరోగ్య కేంద్రాలు & ఆసుపత్రులు" },
  { id: "municipal", labelEn: "Municipal Offices", labelTe: "మున్సిపల్ కార్యాలయాలు" },
  { id: "panchayat", labelEn: "Panchayat Offices", labelTe: "పంచాయతీ కార్యాలయాలు" },
  { id: "water_supply", labelEn: "Water Supply", labelTe: "తాగునీటి సరఫరా" },
  { id: "electricity", labelEn: "Electricity Offices", labelTe: "విద్యుత్ కార్యాలయాలు" },
  { id: "district_admin", labelEn: "District Administration", labelTe: "జిల్లా పరిపాలన" },
  { id: "rural_development", labelEn: "Rural Development", labelTe: "గ్రామీణాభివృద్ధి" },
];
