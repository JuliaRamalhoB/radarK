export type Kind =
  | "internship"
  | "job_entry"
  | "hackathon"
  | "competition"
  | "event"
  | "research";

export type Pay = "paid" | "unpaid" | "unknown";
export type WorkMode = "remote" | "onsite" | "hybrid" | "unknown";

export type Opportunity = {
  id: string;
  kind: Kind;
  title: string;
  organization: string | null;
  description: string;
  url: string;
  location: string | null;
  country: string | null;
  mode: WorkMode;
  tags: string[];
  areas: string[];
  posted_at: string | null;
  deadline: string | null;
  prize: string | null;
  pay: Pay;
  pay_detail: string | null;
  attribution: string | null;
  first_seen_at: string;
  status: "open" | "closed";
  source: string;
};

export type RadarStats = {
  open: number;
  paid: number;
  jobs: number;
  events: number;
  points: { country: string; city: string | null; count: number }[];
};
