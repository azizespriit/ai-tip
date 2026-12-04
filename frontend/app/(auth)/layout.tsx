import { GuestGuard } from "@/features/auth/components/guest-guard";
import { ThemeToggle } from "@/components/theme-toggle";

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <GuestGuard>
      <div className="relative flex min-h-svh flex-col items-center justify-center bg-background px-4 py-12">
        {/* Background decoration */}
        <div className="pointer-events-none absolute inset-0 overflow-hidden">
          <div className="absolute -top-1/4 left-1/2 h-[600px] w-[600px] -translate-x-1/2 rounded-full bg-primary/5 blur-3xl" />
          <div className="absolute -bottom-1/4 right-0 h-[400px] w-[400px] rounded-full bg-primary/3 blur-3xl" />
        </div>

        {/* Theme toggle — top-right */}
        <div className="absolute right-4 top-4 z-10">
          <ThemeToggle />
        </div>

        {/* Content */}
        <div className="relative z-10 w-full max-w-3xl">{children}</div>
      </div>
    </GuestGuard>
  );
}
