"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

export async function post(
  prevState:
    | undefined
    | { errors: null }
    | { errors: { text?: string; root?: string } },
  actionPayload: FormData,
): Promise<typeof prevState> {
  let json;
  try {
    const text = actionPayload.get("text");

    if (!text || typeof text !== "string") {
      return { errors: { text: "Post text is required" } };
    }

    const response = await fetch(`${process.env.API_URL}/post`, {
      headers: {
        "Content-Type": "application/json",
        Cookie: decodeURIComponent((await cookies()).toString()),
      },
      method: "POST",
      body: JSON.stringify({ text }),
    });

    if (!response.ok) {
      throw new Error("Error posting");
    }

    json = await response.json();
  } catch (error) {
    return { errors: { root: "Posting failed" } };
  }

  const searchParams = new URLSearchParams({
    repo: json.repo,
    rkey: json.rkey,
    pds_url: json.pds_url,
    at_uri: json.at_uri,
  });
  redirect(`/post/success?${searchParams.toString()}`);
}
