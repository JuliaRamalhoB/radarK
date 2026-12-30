"use client";

import { useRouter } from "next/navigation";
import Button from "./Button";
import { createBrowserSupabase } from "@/lib/supabase/client";

export default function AuthButtons({ signedIn }: { signedIn: boolean }) {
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

  return signedIn ? (
    <Button onClick={sair}>Sair</Button>
  ) : (
    <Button variant="primary" fullWidthOnMobile={false} onClick={entrar}>
      Entrar com Google
    </Button>
  );
}
