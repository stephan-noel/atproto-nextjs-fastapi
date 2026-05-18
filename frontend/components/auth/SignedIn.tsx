import { getSession } from "@/lib/auth/session";

export async function SignedIn({ children }: { children: React.ReactNode }) {
  const session = await getSession();

  if (!session) {
    return null;
  }

  return children;
}
