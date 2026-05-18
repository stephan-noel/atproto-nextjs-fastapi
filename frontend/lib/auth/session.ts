import { cookies } from "next/headers";

type Did = `did:plc:${string}` | `did:web:${string}`;

export async function getSession(): Promise<{ did: Did } | null> {
  const did = await getDid();
  const sessionId = await getSessionId();

  if (!did || !sessionId) return null;

  try {
    return { did } satisfies { did: Did };
  } catch {
    return null;
  }
}

export async function getDid(): Promise<Did | null> {
  const cookieStore = await cookies();

  return (cookieStore.get("user_did")?.value as Did) ?? null;
}

async function getSessionId(): Promise<string | null> {
  const cookieStore = await cookies();

  return cookieStore.get("session_id")?.value ?? null;
}
