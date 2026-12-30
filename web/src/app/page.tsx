import Header from "@/components/Header";

export default function Home() {
  return (
    <div className="mx-auto max-w-[1152px] px-6 sm:px-12">
      <Header right={null} />
      <main className="py-16">
        <h1 className="font-serif text-[44px] leading-[48px] tracking-[-1px]">
          Estágios e hackathons
          <br />
          que <span className="text-blue">encaixam</span>
          <br />
          em você.
        </h1>
      </main>
    </div>
  );
}
