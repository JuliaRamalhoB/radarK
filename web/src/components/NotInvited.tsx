import AuthButtons from "@/components/AuthButtons";

/** Shown to signed-in visitors whose e-mail is not on the invite list. */
export default function NotInvited({ email }: { email: string }) {
  return (
    <section className="flex flex-col items-start gap-6 border-t-2 border-ink py-12">
      <p>
        Seu e-mail ainda não está na lista de convidados. Peça acesso a quem te enviou o
        link.
      </p>
      <AuthButtons email={email} />
    </section>
  );
}
