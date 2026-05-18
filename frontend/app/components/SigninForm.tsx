"use client";

import { ErrorMessage } from "@/components/form/ErrorMessage";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { signIn } from "@/app/oauth/actions";
import { useSearchParams } from "next/navigation";
import { useActionState, useId } from "react";

export function SigninForm() {
  const [state, action, pending] = useActionState(signIn, { errors: null });

  const redirectError = useSearchParams().get("error");
  const handleId = useId();
  return (
    <form action={action} className="space-y-4">
      <div>
        <Label htmlFor={handleId}>Handle</Label>
        <Input
          id={handleId}
          name="handle"
          type="text"
          placeholder="user.example.com"
        />
      </div>
      {state?.errors?.handle && (
        <ErrorMessage>{state.errors.handle}</ErrorMessage>
      )}
      <Button type="submit" size="lg" className="w-full">
        {pending ? "Signing in..." : "Sign in"}
      </Button>
      {state?.errors?.root && <ErrorMessage>{state.errors.root}</ErrorMessage>}
      {redirectError && (
        <ErrorMessage>An error occurred while signing you in</ErrorMessage>
      )}
    </form>
  );
}
