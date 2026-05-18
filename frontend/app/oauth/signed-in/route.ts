import { NextResponse } from "next/server";

const PUBLIC_URL = process.env.PUBLIC_URL || "http://127.0.0.1:3000";

export async function GET() {
  try {
    const response = NextResponse.redirect(new URL("/", PUBLIC_URL));

    return response;
  } catch (error) {
    return NextResponse.redirect(new URL("/?error=signin_failed", PUBLIC_URL));
  }
}
