import { cn } from "@/lib/cn";

export function ErrorMessage({
  className,
  children,
  ...props
}: React.ComponentProps<"p">) {
  return (
    <p className={cn("text-red-500 text-sm", className)} {...props}>
      {children}
    </p>
  );
}
