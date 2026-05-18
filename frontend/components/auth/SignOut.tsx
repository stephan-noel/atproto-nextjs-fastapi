import { signOut } from "@/app/oauth/actions";

export function SignOut({
  children,
  ...props
}: Omit<React.ComponentProps<"form">, "action">) {
  return (
    <form action={signOut} {...props}>
      {children}
    </form>
  );
}
