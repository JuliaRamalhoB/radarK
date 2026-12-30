"use client";

import { useRouter } from "next/navigation";
import Button from "./Button";
import { createBrowserSupabase } from "@/lib/supabase/client";

/** email: null quando anônimo; o email da sessão quando logado. */
export default function AuthButtons({ email }: { email: string | null }) {
  const router = useRouter();

  async function entrar() {
    await createBrowserSupabase().auth.signInWithOAuth({
      provider: "google",
      options: { redirectTo: `${location.origin}/auth/callback` },
    });
  }

  async function sair() {
    await createBrowserSupabase().auth.signOut();
    router.refresh();
  }

  return email !== null ? (
    <div className="flex min-w-0 items-center gap-4">
      <span
        className="max-w-[120px] truncate font-mono text-[13px] sm:max-w-[240px]"
        title={email}
      >
        {email}
      </span>
      <Button onClick={sair}>Sair</Button>
    </div>
  ) : (
    <Button variant="primary" fullWidthOnMobile={false} onClick={entrar}>
      Entrar com Google
    </Button>
  );
}
