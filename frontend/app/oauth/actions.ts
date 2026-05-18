"use server";

import { redirect } from "next/navigation";
import { cookies } from "next/headers";

export async function signIn(
  prevState: { errors: null } | { errors: { handle?: string; root?: string } },
  actionPayload: FormData,
): Promise<typeof prevState> {
  let response;
  try {
    const handle = actionPayload.get("handle");

    if (!handle || typeof handle !== "string") {
      return { errors: { handle: "Handle is required" } };
    }

    response = await fetch(`${process.env.API_URL}/oauth/login`, {
      headers: {
        "Content-Type": "application/json",
      },
      method: "POST",
      body: JSON.stringify({ username: handle }),
    });
  } catch (error) {
    return { errors: { root: "Sign in failed" } };
  }

  if (response.redirected) {
    redirect(response.url);
  }

  return {
    errors: { root: "Could not redirect to your authorization server" },
  };
}

export async function signOut() {
  const cookieStore = await cookies();
  const did = cookieStore.get("user_did")?.value;

  try {
    if (did) {
      const response = await fetch(`${process.env.API_URL}/oauth/logout`, {
        method: "POST",
        headers: {
          Cookie: decodeURIComponent(cookieStore.toString()),
        },
      });

      if (!response.ok) {
        throw new Error("Error signing out");
      }
    }
  } catch (e) {
    throw e;
  }
  cookieStore.delete("user_did");
  cookieStore.delete("session_id");
  redirect("/");
}
