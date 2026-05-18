"use client";

import { ErrorMessage } from "@/components/form/ErrorMessage";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { useActionState, useId } from "react";
import { Textarea } from "@/components/ui/textarea";
import { post } from "../actions";

export function PostForm() {
  const [state, action, pending] = useActionState(post, { errors: null });

  const postControlId = useId();
  return (
    <form action={action} className="space-y-4 max-w-96">
      <div>
        <Label htmlFor={postControlId} className="sr-only">
          Post
        </Label>
        <Textarea
          id={postControlId}
          name="text"
          required
          autoFocus
          placeholder="What's up?"
          defaultValue={
            "I'm testing the Python #ExampleOAuthClient with NextJS"
          }
        />
      </div>
      {state?.errors?.text && <ErrorMessage>{state.errors.text}</ErrorMessage>}
      <Button type="submit" size="lg" className="w-full">
        {pending ? "Poasting..." : "Poast!"}
      </Button>
      {state?.errors?.root && <ErrorMessage>{state.errors.root}</ErrorMessage>}
    </form>
  );
}
