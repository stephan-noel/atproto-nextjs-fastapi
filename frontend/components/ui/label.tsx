import { cn } from "@/lib/cn";

export function Label({
  children,
  className,
  ...props
}: React.ComponentProps<"label">) {
  return (
    <label
      className={cn(
        "block text-sm font-medium text-zinc-700 dark:text-zinc-300 mb-1",
        className,
      )}
      {...props}
    >
      {children}
    </label>
  );
}
