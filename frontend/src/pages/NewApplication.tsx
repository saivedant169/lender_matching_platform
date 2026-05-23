import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type {
  ApplicationCreate,
  BusinessCreditIn,
  BusinessIn,
  GuarantorIn,
  LoanRequestIn,
} from "../api/types";
import {
  Button,
  Card,
  Checkbox,
  ErrorBanner,
  Field,
  SectionTitle,
  Select,
  TextInput,
} from "../components/ui";

const numOrNull = (v: string) => (v.trim() === "" ? null : Number(v));

export default function NewApplication() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [externalRef, setExternalRef] = useState("");
  const [business, setBusiness] = useState<BusinessIn>({
    legal_name: "",
    industry: "Construction",
    state: "TX",
    years_in_business: 5,
    annual_revenue: 750000,
    business_type: "llc",
    is_startup: false,
    has_physical_location: true,
  });
  const [loan, setLoan] = useState<LoanRequestIn>({
    amount: 75000,
    term_months: 60,
    equipment_type: "Excavator",
    equipment_year: 2021,
    equipment_condition: "used",
    down_payment: 7500,
    is_private_party: false,
    is_titled: false,
  });
  const [guarantor, setGuarantor] = useState<GuarantorIn>({
    name: "",
    ownership_pct: 100,
    fico: 710,
    is_homeowner: true,
    is_us_citizen: true,
    has_bankruptcy: false,
    bankruptcy_discharge_years: null,
    has_judgments: false,
    has_foreclosures: false,
    has_repossessions: false,
    has_tax_liens: false,
    has_recent_collections: false,
    revolving_balance: null,
    unsecured_debt: null,
  });
  const [credit, setCredit] = useState<BusinessCreditIn>({
    paynet_score: 670,
    transunion_score: 700,
    comparable_credit_amount: null,
    trade_lines: null,
  });

  const upBiz = (p: Partial<BusinessIn>) => setBusiness((b) => ({ ...b, ...p }));
  const upLoan = (p: Partial<LoanRequestIn>) => setLoan((l) => ({ ...l, ...p }));
  const upG = (p: Partial<GuarantorIn>) => setGuarantor((g) => ({ ...g, ...p }));
  const upCredit = (p: Partial<BusinessCreditIn>) => setCredit((c) => ({ ...c, ...p }));

  const submit = useMutation({
    mutationFn: async () => {
      const payload: ApplicationCreate = {
        external_ref: externalRef || null,
        business,
        guarantors: [guarantor],
        business_credit: credit,
        loan_request: loan,
      };
      const app = await api.createApplication(payload);
      await api.underwrite(app.id);
      return app.id;
    },
    onSuccess: (id) => {
      queryClient.invalidateQueries({ queryKey: ["applications"] });
      navigate(`/applications/${id}`);
    },
  });

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">New application</h1>
        <p className="text-sm text-slate-500">
          Enter the borrower profile; on submit the underwriting workflow runs against all
          lenders.
        </p>
      </div>

      <form
        className="space-y-6"
        onSubmit={(e) => {
          e.preventDefault();
          submit.mutate();
        }}
      >
        <Card className="p-5">
          <SectionTitle>Business</SectionTitle>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Legal name">
              <TextInput
                required
                value={business.legal_name}
                onChange={(e) => upBiz({ legal_name: e.target.value })}
                placeholder="Acme Builders LLC"
              />
            </Field>
            <Field label="Industry">
              <TextInput
                required
                value={business.industry}
                onChange={(e) => upBiz({ industry: e.target.value })}
              />
            </Field>
            <Field label="State" hint="Two-letter code">
              <TextInput
                required
                maxLength={2}
                value={business.state}
                onChange={(e) => upBiz({ state: e.target.value.toUpperCase() })}
              />
            </Field>
            <Field label="Years in business">
              <TextInput
                type="number"
                step="0.5"
                value={business.years_in_business}
                onChange={(e) => upBiz({ years_in_business: Number(e.target.value) })}
              />
            </Field>
            <Field label="Annual revenue (USD)">
              <TextInput
                type="number"
                value={business.annual_revenue ?? ""}
                onChange={(e) => upBiz({ annual_revenue: numOrNull(e.target.value) })}
              />
            </Field>
            <Field label="Business type">
              <Select
                value={business.business_type}
                onChange={(e) => upBiz({ business_type: e.target.value as BusinessIn["business_type"] })}
              >
                <option value="llc">LLC</option>
                <option value="corporation">Corporation</option>
                <option value="sole_proprietor">Sole proprietor</option>
                <option value="partnership">Partnership</option>
              </Select>
            </Field>
            <div className="flex items-center gap-6 pt-6">
              <Checkbox label="Startup" checked={business.is_startup} onChange={(v) => upBiz({ is_startup: v })} />
              <Checkbox
                label="Has physical location"
                checked={business.has_physical_location}
                onChange={(v) => upBiz({ has_physical_location: v })}
              />
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <SectionTitle>Loan request</SectionTitle>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Amount (USD)">
              <TextInput
                required
                type="number"
                value={loan.amount}
                onChange={(e) => upLoan({ amount: Number(e.target.value) })}
              />
            </Field>
            <Field label="Term (months)">
              <TextInput
                required
                type="number"
                value={loan.term_months}
                onChange={(e) => upLoan({ term_months: Number(e.target.value) })}
              />
            </Field>
            <Field label="Equipment type">
              <TextInput
                required
                value={loan.equipment_type}
                onChange={(e) => upLoan({ equipment_type: e.target.value })}
              />
            </Field>
            <Field label="Equipment year">
              <TextInput
                type="number"
                value={loan.equipment_year ?? ""}
                onChange={(e) => upLoan({ equipment_year: numOrNull(e.target.value) })}
              />
            </Field>
            <Field label="Condition">
              <Select
                value={loan.equipment_condition ?? ""}
                onChange={(e) =>
                  upLoan({ equipment_condition: (e.target.value || null) as LoanRequestIn["equipment_condition"] })
                }
              >
                <option value="">—</option>
                <option value="new">New</option>
                <option value="used">Used</option>
              </Select>
            </Field>
            <Field label="Down payment (USD)">
              <TextInput
                type="number"
                value={loan.down_payment}
                onChange={(e) => upLoan({ down_payment: Number(e.target.value) })}
              />
            </Field>
            <div className="flex items-center gap-6 pt-6">
              <Checkbox label="Private-party sale" checked={loan.is_private_party} onChange={(v) => upLoan({ is_private_party: v })} />
              <Checkbox label="Titled asset" checked={loan.is_titled} onChange={(v) => upLoan({ is_titled: v })} />
            </div>
          </div>
        </Card>

        <Card className="p-5">
          <SectionTitle>Primary guarantor</SectionTitle>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Name">
              <TextInput value={guarantor.name ?? ""} onChange={(e) => upG({ name: e.target.value })} />
            </Field>
            <Field label="FICO">
              <TextInput
                type="number"
                value={guarantor.fico ?? ""}
                onChange={(e) => upG({ fico: numOrNull(e.target.value) })}
              />
            </Field>
            <Field label="Ownership %">
              <TextInput
                type="number"
                value={guarantor.ownership_pct}
                onChange={(e) => upG({ ownership_pct: Number(e.target.value) })}
              />
            </Field>
            {guarantor.has_bankruptcy && (
              <Field label="Years since BK discharge">
                <TextInput
                  type="number"
                  value={guarantor.bankruptcy_discharge_years ?? ""}
                  onChange={(e) => upG({ bankruptcy_discharge_years: numOrNull(e.target.value) })}
                />
              </Field>
            )}
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            <Checkbox label="Homeowner" checked={guarantor.is_homeowner} onChange={(v) => upG({ is_homeowner: v })} />
            <Checkbox label="US citizen" checked={guarantor.is_us_citizen} onChange={(v) => upG({ is_us_citizen: v })} />
            <Checkbox label="Bankruptcy" checked={guarantor.has_bankruptcy} onChange={(v) => upG({ has_bankruptcy: v })} />
            <Checkbox label="Judgments" checked={guarantor.has_judgments} onChange={(v) => upG({ has_judgments: v })} />
            <Checkbox label="Foreclosures" checked={guarantor.has_foreclosures} onChange={(v) => upG({ has_foreclosures: v })} />
            <Checkbox label="Repossessions" checked={guarantor.has_repossessions} onChange={(v) => upG({ has_repossessions: v })} />
            <Checkbox label="Tax liens" checked={guarantor.has_tax_liens} onChange={(v) => upG({ has_tax_liens: v })} />
            <Checkbox
              label="Recent collections"
              checked={guarantor.has_recent_collections}
              onChange={(v) => upG({ has_recent_collections: v })}
            />
          </div>
        </Card>

        <Card className="p-5">
          <SectionTitle>Business credit</SectionTitle>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="PayNet MasterScore">
              <TextInput
                type="number"
                value={credit.paynet_score ?? ""}
                onChange={(e) => upCredit({ paynet_score: numOrNull(e.target.value) })}
              />
            </Field>
            <Field label="TransUnion score">
              <TextInput
                type="number"
                value={credit.transunion_score ?? ""}
                onChange={(e) => upCredit({ transunion_score: numOrNull(e.target.value) })}
              />
            </Field>
            <Field label="Largest comparable credit (USD)">
              <TextInput
                type="number"
                value={credit.comparable_credit_amount ?? ""}
                onChange={(e) => upCredit({ comparable_credit_amount: numOrNull(e.target.value) })}
              />
            </Field>
            <Field label="Trade lines">
              <TextInput
                type="number"
                value={credit.trade_lines ?? ""}
                onChange={(e) => upCredit({ trade_lines: numOrNull(e.target.value) })}
              />
            </Field>
          </div>
        </Card>

        {submit.isError && <ErrorBanner message={(submit.error as Error).message} />}

        <div className="flex items-center gap-3">
          <Button type="submit" disabled={submit.isPending}>
            {submit.isPending ? "Running underwriting…" : "Create & run underwriting"}
          </Button>
          <Button type="button" variant="secondary" onClick={() => navigate("/")}>
            Cancel
          </Button>
        </div>
      </form>
    </div>
  );
}
