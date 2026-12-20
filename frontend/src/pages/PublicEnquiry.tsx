import { useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { toast } from "sonner";

import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { apiPost } from "@/lib/api";
import { fetchBusiness, BUSINESS_KEY } from "@/lib/leads";
import type { Lead, LeadCreate } from "@/lib/types";

export default function PublicEnquiry() {
  const businessQuery = useQuery({ queryKey: BUSINESS_KEY, queryFn: fetchBusiness });
  const business = businessQuery.data;
  const [form, setForm] = useState<LeadCreate>({
    name: "",
    contact: "",
    service: "",
    message: "",
    website: "",
  });
  const [submitting, setSubmitting] = useState(false);

  const update = (key: keyof LeadCreate, value: string) =>
    setForm((current) => ({ ...current, [key]: value }));

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    try {
      await apiPost<Lead>("/leads", {
        ...form,
        service: form.service || business?.services[0] || "General enquiry",
      });
      toast.success("Your enquiry has been received. The business will follow up with you.");
      setForm({ name: "", contact: "", service: "", message: "", website: "" });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Please try again.";
      toast.error(message.includes("429") ? "Too many attempts. Please wait a few minutes." : "We couldn't submit your enquiry. Please check the details and try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppShell>
      <div className="mx-auto grid max-w-5xl gap-8 lg:grid-cols-[1fr_1.05fr] lg:items-center">
        <section className="space-y-5">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-emerald-700">Enquiry form</p>
          <h1 className="font-heading text-4xl font-extrabold tracking-tight text-[#14261C] sm:text-5xl">
            {business?.name || "Missed Lead Recovery"}
          </h1>
          <p className="max-w-xl text-lg leading-relaxed text-[#4B6354]">
            {business?.tagline || "Never lose another enquiry again."}
          </p>
          <div className="rounded-2xl border border-[#DDE9E0] bg-white p-5">
            <h2 className="font-semibold text-[#14261C]">What happens next?</h2>
            <ol className="mt-3 space-y-2 text-sm text-[#4B6354]">
              <li>1. Share your contact details and what you need.</li>
              <li>2. Your enquiry is added to the business follow-up list.</li>
              <li>3. The business owner can review it and contact you.</li>
            </ol>
          </div>
          <p className="text-xs text-[#64776A]">
            Your contact details are shared with this business so it can respond to your enquiry.
          </p>
        </section>

        <form onSubmit={submit} className="space-y-5 rounded-2xl border border-[#DDE9E0] bg-white p-6 shadow-sm sm:p-8">
          <div>
            <h2 className="font-heading text-2xl font-bold text-[#14261C]">Send an enquiry</h2>
            <p className="mt-1 text-sm text-[#64776A]">Fields marked required must be completed.</p>
          </div>
          <div className="space-y-2">
            <Label htmlFor="enquiry-name">Your name</Label>
            <Input id="enquiry-name" required minLength={2} maxLength={80} value={form.name} onChange={(e) => update("name", e.target.value)} autoComplete="name" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="enquiry-contact">Phone number or email</Label>
            <Input id="enquiry-contact" required minLength={5} maxLength={120} value={form.contact} onChange={(e) => update("contact", e.target.value)} autoComplete="email" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="enquiry-service">Service you are interested in</Label>
            <select id="enquiry-service" required value={form.service || business?.services[0] || ""} onChange={(e) => update("service", e.target.value)} className="h-10 w-full rounded-lg border border-input bg-white px-3 text-sm">
              {(business?.services?.length ? business.services : ["Consultation", "Standard Service", "Other"]).map((service) => <option key={service} value={service}>{service}</option>)}
            </select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="enquiry-message">How can we help?</Label>
            <Textarea id="enquiry-message" required minLength={5} maxLength={1000} rows={4} value={form.message} onChange={(e) => update("message", e.target.value)} />
          </div>
          <div aria-hidden="true" className="pointer-events-none absolute -left-[10000px] top-auto h-px w-px overflow-hidden">
            <label htmlFor="website">Leave this field empty</label>
            <input id="website" name="website" tabIndex={-1} autoComplete="off" value={form.website || ""} onChange={(e) => update("website", e.target.value)} />
          </div>
          <Button type="submit" className="h-11 w-full bg-[#15803D] hover:bg-[#166534]" disabled={submitting}>
            {submitting ? "Submitting..." : "Submit enquiry"}
          </Button>
          <p className="text-center text-xs text-[#64776A]">Already the owner? <Link to="/login" className="font-semibold text-emerald-700 hover:underline">Sign in here</Link>.</p>
        </form>
      </div>
    </AppShell>
  );
}
