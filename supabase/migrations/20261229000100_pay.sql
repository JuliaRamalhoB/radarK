alter table public.opportunities
  add column pay text not null default 'unknown' check (pay in ('paid','unpaid','unknown')),
  add column pay_detail text;

create index opportunities_pay_idx on public.opportunities (pay);
