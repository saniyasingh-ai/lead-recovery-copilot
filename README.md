# Lead Recovery Copilot

I built Lead Recovery Copilot to solve a simple problem I noticed in small service businesses: enquiries can get missed, and it is easy to forget which person needs a reply or follow-up.

The app gives a business owner one place to collect enquiries, track their status and see which follow-ups are due. It also includes an AI-assisted reply feature, with safeguards so the generated message does not invent booking details or business policies.

**Live demo:** https://stan-connect.onrender.com/

> The live demo link above is the Stan Connect deployment, not this project. A dedicated Lead Recovery Copilot demo URL still needs to be added here.

## What it does

- **Public enquiry form:** customers can submit their name, contact details, service of interest and message.
- **Owner dashboard:** the business owner can review enquiries and manage them in one place.
- **Lead status tracking:** enquiries can move through New, Acknowledgement Sent, Follow-up Due, Booked and Closed.
- **Follow-up reminders:** owners can set a follow-up time and see overdue items. Booked and closed leads are not treated as active follow-ups.
- **Quick acknowledgement:** creates a message that the owner can copy or open in a messaging app. The current flow does not send messages automatically.
- **AI-assisted replies:** uses the lead details to draft a response. The prompt rules tell the model not to claim a booking is confirmed unless the lead is actually marked Booked, and not to guess missing details.
- **Demo data:** clearly labelled fictional leads can be loaded to explore the dashboard without using real customer information.

## How it is built

| Part | Technology |
| --- | --- |
| Backend API | Python, FastAPI, Pydantic |
| Database | MongoDB, Motor |
| Frontend | React 19, TypeScript, Vite |
| UI | Tailwind CSS, shadcn/ui |
| Data fetching | TanStack Query |
| AI reply drafting | Gemini integration |

The backend is split into routers, models and shared library code. The frontend keeps API calls and shared types in a separate library, with page-level screens and reusable components.

## A few decisions I made

- I keep the public enquiry form separate from the owner-only lead management routes. Customer contact details should not be exposed through the public form.
- Lead status is treated as the source of truth for booking language. An AI-generated reply must not tell someone they are booked just because they asked for an appointment.
- Demo records are labelled as demo data so they are not confused with real customer enquiries.
- Acknowledgement is a copy/open-message workflow in this version. It does not silently send WhatsApp, SMS or email messages.

## Run locally

The project uses a FastAPI backend, a React/Vite frontend and MongoDB. You will need Python, Node.js and a MongoDB connection.

1. Clone the repository.
2. Install the backend dependencies from `backend/requirements.txt`.
3. Configure the backend environment variables in a local `.env` file. Do not commit secrets.
4. Start the FastAPI backend.
5. Install the frontend dependencies in `frontend/` and start the Vite development server.

The exact environment variable names and start commands should be checked against the current deployment configuration before using this section as a setup guide. I am keeping this note here rather than guessing at configuration values.

## Tests

Backend tests use pytest. The repository also includes a frontend build and TypeScript checks.

Run the checks from the relevant project directories using the scripts and test configuration in the repository. Test results should be reported only after running them against the current commit.

## Current limitations

- Messages are drafted for the owner to review; they are not automatically sent.
- AI output should be checked by the owner before it is sent to a customer.
- This project is a working portfolio build, not a claim that a business has recovered a measured amount of revenue.
- The demo records are fictional and should not be presented as real customers.

## What I want to improve next

- Add a clear first-run setup guide with the exact environment variables.
- Add end-to-end tests for the main enquiry-to-follow-up journey.
- Improve the deployment and demo experience so someone can try the product without needing a personal setup.
- Add message delivery only with proper consent, provider integration and delivery-status handling.

---

Built as a hands-on project to learn how a small business workflow can be turned into a usable full-stack application.
