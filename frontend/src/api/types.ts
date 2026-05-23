// TypeScript mirrors of the backend Pydantic schemas.

export type BusinessType = "corporation" | "llc" | "sole_proprietor" | "partnership";
export type EquipmentCondition = "new" | "used";

export interface BusinessIn {
  legal_name: string;
  industry: string;
  state: string;
  years_in_business: number;
  annual_revenue?: number | null;
  business_type: BusinessType;
  is_startup: boolean;
  has_physical_location: boolean;
}

export interface GuarantorIn {
  name?: string | null;
  ownership_pct: number;
  fico?: number | null;
  is_homeowner: boolean;
  is_us_citizen: boolean;
  has_bankruptcy: boolean;
  bankruptcy_discharge_years?: number | null;
  has_judgments: boolean;
  has_foreclosures: boolean;
  has_repossessions: boolean;
  has_tax_liens: boolean;
  has_recent_collections: boolean;
  revolving_balance?: number | null;
  unsecured_debt?: number | null;
}

export interface BusinessCreditIn {
  paynet_score?: number | null;
  transunion_score?: number | null;
  comparable_credit_amount?: number | null;
  trade_lines?: number | null;
}

export interface LoanRequestIn {
  amount: number;
  term_months: number;
  equipment_type: string;
  equipment_year?: number | null;
  equipment_condition?: EquipmentCondition | null;
  equipment_description?: string | null;
  down_payment: number;
  is_private_party: boolean;
  is_titled: boolean;
}

export interface ApplicationCreate {
  external_ref?: string | null;
  business: BusinessIn;
  guarantors: GuarantorIn[];
  business_credit: BusinessCreditIn;
  loan_request: LoanRequestIn;
}

export interface ApplicationSummary {
  id: number;
  status: string;
  external_ref?: string | null;
  created_at?: string | null;
  business_name?: string | null;
  industry?: string | null;
  state?: string | null;
  amount?: number | null;
}

export interface ApplicationOut {
  id: number;
  status: string;
  external_ref?: string | null;
  created_at?: string;
  updated_at?: string;
  business?: (BusinessIn & { id: number }) | null;
  guarantors: (GuarantorIn & { id: number })[];
  business_credit?: (BusinessCreditIn & { id: number }) | null;
  loan_request?: (LoanRequestIn & { id: number }) | null;
}

export interface CriterionResult {
  program_id?: number | null;
  program_name?: string | null;
  rule_type: string;
  label: string;
  passed: boolean;
  is_hard: boolean;
  required?: string | null;
  actual?: string | null;
  message: string;
}

export interface MatchResult {
  id: number;
  lender_id: number;
  lender_name: string;
  eligible: boolean;
  best_program_id?: number | null;
  best_program_name?: string | null;
  rate?: string | null;
  fit_score: number;
  summary?: string | null;
  criteria: CriterionResult[];
}

export interface MatchRunSummary {
  id: number;
  application_id: number;
  status: string;
  started_at?: string | null;
  completed_at?: string | null;
  error?: string | null;
  summary: Record<string, unknown>;
}

export interface MatchRun extends MatchRunSummary {
  results: MatchResult[];
}

export interface RuleOut {
  id: number;
  lender_id: number;
  program_id?: number | null;
  rule_type: string;
  params: Record<string, unknown>;
  label?: string | null;
  message_template?: string | null;
  weight: number;
  hard: boolean;
  active: boolean;
  sort_order: number;
}

export interface ProgramOut {
  id: number;
  lender_id: number;
  name: string;
  family?: string | null;
  tier_rank: number;
  rate?: string | null;
  description?: string | null;
  active: boolean;
  sort_order: number;
  rules: RuleOut[];
}

export interface LenderSummary {
  id: number;
  name: string;
  slug: string;
  active: boolean;
  description?: string | null;
  source_document?: string | null;
}

export interface LenderOut extends LenderSummary {
  contact: Record<string, unknown>;
  programs: ProgramOut[];
  rules: RuleOut[];
}

export interface RuleParamSpec {
  name: string;
  type: string;
  required: boolean;
  description?: string | null;
}

export interface RuleTypeInfo {
  rule_type: string;
  label: string;
  description: string;
  params: RuleParamSpec[];
}
