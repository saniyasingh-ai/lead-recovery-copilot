import { useState } from "react";
import { Navigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";

import { AppShell } from "@/components/AppShell";
import { BusinessSettingsDialog } from "@/components/BusinessSettingsDialog";
import { LeadActionModal } from "@/components/LeadActionModal";
import { LeadStatusBadge } from "@/components/LeadStatusBadge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiGet } from "@/lib/api";
import { useSession } from "@/lib/session";
import { BUSINESS_KEY, fetchBusiness, fetchLeadStats, fetchLeads, fetchReminders, LEAD_STATS_KEY, LEADS_KEY, REMINDERS_KEY, useClearDemoLeads, useSeedDemoLeads } from "@/lib/leads";
import { formatDateTime, followUpState, relativeTime } from "@/lib/format";
import { LEAD_STATUSES } from "@/lib/types";
import type { AiReply, Lead, LeadStats, Reminders } from "@/lib/types";

export default function Dashboard() {
  const { owner, isLoading: sessionLoading } = useSession();
  const [status, setStatus] = useState("all");
  const [search, setSearch] = useState("");
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [aiReply, setAiReply] = useState<AiReply | null>(null);
  const [aiBusy, setAiBusy] = useState(false);

  const leadsQuery = useQuery({ queryKey: [...LEADS_KEY, status, search], queryFn: () => fetchLeads(status, search), enabled: !!owner });
  const statsQuery = useQuery({ queryKey: LEAD_STATS_KEY, queryFn: fetchLeadStats, enabled: !!owner });
  const remindersQuery = useQuery({ queryKey: REMINDERS_KEY, queryFn: fetchReminders, enabled: !!owner });
  const businessQuery = useQuery({ queryKey: BUSINESS_KEY, queryFn: fetchBusiness, enabled: !!owner });
  const seed = useSeedDemoLeads();
  const clear = useClearDemoLeads();

  if (sessionLoading) return <AppShell><p className="text-sm text-[#64776A]">Checking your session...</p></AppShell>;
  if (!owner) return <Navigate to="/login" replace />;

  const leads = leadsQuery.data ?? [];
  const stats: LeadStats = statsQuery.data ?? { total: 0, new: 0, followups_due: 0, booked: 0 };
  const reminders: Reminders = remindersQuery.data ?? { overdue: [], upcoming: [] };

  async function generateReply(lead: Lead) {
    setAiBusy(true);
    try {
      const result = await apiGet<never>("/auth/me"); // session preflight; AI generation is a POST below.
      void result;
      const reply = await (await import("@/lib/api")).apiPost<AiReply>("/ai/reply", { lead_id: lead.id });
      setAiReply(reply);
    } catch {
      setAiReply(null);
    } finally {
      setAiBusy(false);
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <section className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-emerald-700">Owner dashboard</p>
            <h1 className="mt-1 font-heading text-3xl font-extrabold text-[#14261C]">Your enquiries</h1>
            <p className="mt-1 text-sm text-[#64776A]">Signed in as {owner.email}. Keep every follow-up moving.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" onClick={() => setSettingsOpen(true)}>Business settings</Button>
            <Button variant="outline" onClick={() => seed.mutate()} disabled={seed.isPending}>Load demo leads</Button>
            <Button variant="outline" onClick={() => clear.mutate()} disabled={clear.isPending}>Clear demo leads</Button>
          </div>
        </section>

        <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {([["Total leads", stats.total], ["New", stats.new], ["Follow-ups due", stats.followups_due], ["Booked", stats.booked]] as const).map(([label, value]) => (
            <div key={label} className="rounded-xl border border-[#DDE9E0] bg-white p-4"><p className="text-sm text-[#64776A]">{label}</p><p className="mt-2 text-3xl font-bold text-[#14261C]">{value}</p></div>
          ))}
        </section>

        <section className="grid gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-[#DDE9E0] bg-white p-4">
            <h2 className="font-semibold text-[#14261C]">Needs attention</h2>
            {reminders.overdue.length ? <ul className="mt-3 space-y-2">{reminders.overdue.slice(0,5).map((lead) => <li key={lead.id} className="flex items-center justify-between gap-3 rounded-lg bg-amber-50 p-3 text-sm"><span><strong>{lead.name}</strong><span className="block text-xs text-amber-800">{followUpState(lead).text}</span></span><Button size="sm" variant="outline" onClick={() => setSelectedLead(lead)}>Open</Button></li>)}</ul> : <p className="mt-3 text-sm text-[#64776A]">No overdue follow-ups right now.</p>}
          </div>
          <div className="rounded-xl border border-[#DDE9E0] bg-white p-4">
            <h2 className="font-semibold text-[#14261C]">Coming up</h2>
            {reminders.upcoming.length ? <ul className="mt-3 space-y-2">{reminders.upcoming.slice(0,5).map((lead) => <li key={lead.id} className="flex items-center justify-between gap-3 rounded-lg bg-emerald-50 p-3 text-sm"><span><strong>{lead.name}</strong><span className="block text-xs text-emerald-800">{formatDateTime(lead.follow_up_at)}</span></span><Button size="sm" variant="outline" onClick={() => setSelectedLead(lead)}>Open</Button></li>)}</ul> : <p className="mt-3 text-sm text-[#64776A]">No upcoming reminders in the next seven days.</p>}
          </div>
        </section>

        <section className="rounded-xl border border-[#DDE9E0] bg-white p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="font-semibold text-[#14261C]">All leads</h2>
            <div className="flex flex-wrap gap-2">
              <Input aria-label="Search leads" placeholder="Search name, contact or service" value={search} onChange={(e) => setSearch(e.target.value)} className="w-64" />
              <select aria-label="Filter status" value={status} onChange={(e) => setStatus(e.target.value)} className="h-9 rounded-lg border border-input bg-white px-3 text-sm">
                <option value="all">All statuses</option>{LEAD_STATUSES.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </div>
          </div>
          {leadsQuery.isLoading ? <p className="py-8 text-sm text-[#64776A]">Loading leads...</p> : leads.length ? (
            <div className="mt-4 divide-y divide-[#E7EEE9]">
              {leads.map((lead) => <div key={lead.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div className="min-w-0"><p className="font-semibold text-[#14261C]">{lead.name} {lead.is_demo ? <span className="text-xs font-normal text-amber-700">DEMO</span> : null}</p><p className="mt-1 truncate text-sm text-[#64776A]">{lead.service} · {lead.contact}</p><p className="mt-1 text-xs text-[#8A9B90]">Received {relativeTime(lead.created_at)}</p></div>
                <div className="flex items-center gap-2"><LeadStatusBadge status={lead.status} /><Button size="sm" variant="outline" onClick={() => setSelectedLead(lead)}>View</Button><Button size="sm" variant="outline" onClick={() => void generateReply(lead)} disabled={aiBusy}>AI reply</Button></div>
              </div>)}
            </div>
          ) : <p className="py-8 text-sm text-[#64776A]">No leads found. Share the public enquiry form to start collecting enquiries.</p>}
        </section>

        {aiReply ? <section className="rounded-xl border border-emerald-200 bg-emerald-50 p-4"><div className="flex items-center justify-between"><h2 className="font-semibold">AI reply draft</h2><Button size="sm" variant="outline" onClick={() => setAiReply(null)}>Close</Button></div><p className="mt-3 whitespace-pre-wrap text-sm">{aiReply.acknowledgement}</p><p className="mt-2 text-xs text-[#64776A]">Generated with {aiReply.model}. Review before sending; nothing is sent automatically.</p></section> : null}
      </div>
      <LeadActionModal lead={selectedLead} open={!!selectedLead} onOpenChange={(open) => { if (!open) setSelectedLead(null); }} />
      <BusinessSettingsDialog business={businessQuery.data} open={settingsOpen} onOpenChange={setSettingsOpen} />
    </AppShell>
  );
}
