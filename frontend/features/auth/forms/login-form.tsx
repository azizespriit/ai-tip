"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { motion } from "motion/react";
import { Mail, Lock } from "lucide-react";
import { toast } from "sonner";

import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Field,
  FieldDescription,
  FieldGroup,
  FieldSeparator,
} from "@/components/ui/field";
import { Spinner } from "@/components/ui/spinner";
import { FloatingInput } from "../components/floating-input";
import { PasswordInput } from "../components/password-input";
import { ThreatIntelIllustration } from "../components/threat-intel-illustration";
import { loginSchema, type LoginFormValues } from "../schemas";
import { useLogin } from "../hooks";
import { ApiClientError } from "../api";

export function LoginForm({
  className,
  ...props
}: React.ComponentProps<"div">) {
  const router = useRouter();
  const login = useLogin();

  const {
    register,
    handleSubmit,
    formState: { errors, touchedFields },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
    mode: "onTouched",
  });

  const onSubmit = handleSubmit(async (data) => {
    try {
      await login.mutateAsync(data);
      toast.success("Welcome back!", { description: "Login successful" });
      router.replace("/dashboard");
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message || "Invalid credentials"
          : "Something went wrong";
      toast.error("Login failed", { description: message });
    }
  });

  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
      className={cn("flex flex-col gap-6", className)}
    >
      <Card className="overflow-hidden p-0">
        <CardContent className="grid p-0 md:grid-cols-2">
          <form onSubmit={onSubmit} className="p-6 md:p-8">
            <FieldGroup>
              <div className="flex flex-col items-center gap-2 text-center">
                <motion.h1
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.1, duration: 0.4 }}
                  className="text-2xl font-bold"
                >
                  Welcome back
                </motion.h1>
                <motion.p
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.2, duration: 0.4 }}
                  className="text-balance text-muted-foreground"
                >
                  Login to your PI Threat Intel account
                </motion.p>
              </div>

              <Field>
                <FloatingInput
                  label="Email address"
                  type="email"
                  autoComplete="email"
                  icon={<Mail className="size-4" />}
                  error={errors.email?.message}
                  touched={touchedFields.email}
                  {...register("email")}
                />
              </Field>

              <Field>
                <div className="flex items-center justify-end mb-1">
                  <a
                    href="#"
                    className="text-xs text-muted-foreground underline-offset-2 hover:underline hover:text-foreground"
                  >
                    Forgot your password?
                  </a>
                </div>
                <PasswordInput
                  label="Password"
                  autoComplete="current-password"
                  icon={<Lock className="size-4" />}
                  error={errors.password?.message}
                  touched={touchedFields.password}
                  {...register("password")}
                />
              </Field>

              <Field>
                <Button
                  type="submit"
                  disabled={login.isPending}
                  className="h-11 w-full font-semibold"
                >
                  {login.isPending ? (
                    <>
                      <Spinner className="mr-2 size-4" />
                      Signing in…
                    </>
                  ) : (
                    "Login"
                  )}
                </Button>
              </Field>

              <FieldSeparator className="*:data-[slot=field-separator-content]:bg-card">
                Or continue with
              </FieldSeparator>

              <Field className="grid grid-cols-3 gap-4">
                <Button variant="outline" type="button" className="h-10">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    viewBox="0 0 24 24"
                    className="size-5"
                  >
                    <path
                      d="M12.48 10.92v3.28h7.84c-.24 1.84-.853 3.187-1.787 4.133-1.147 1.147-2.933 2.4-6.053 2.4-4.827 0-8.6-3.893-8.6-8.72s3.773-8.72 8.6-8.72c2.6 0 4.507 1.027 5.907 2.347l2.307-2.307C18.747 1.44 16.133 0 12.48 0 5.867 0 .307 5.387.307 12s5.56 12 12.173 12c3.573 0 6.267-1.173 8.373-3.36 2.16-2.16 2.84-5.213 2.84-7.667 0-.76-.053-1.467-.173-2.053H12.48z"
                      fill="currentColor"
                    />
                  </svg>
                  <span className="sr-only">Login with Google</span>
                </Button>
                <Button variant="outline" type="button" className="h-10">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    viewBox="0 0 23 23"
                    className="size-5"
                  >
                    <path fill="currentColor" d="M0 0h11v11H0z" opacity="0.8" />
                    <path
                      fill="currentColor"
                      d="M12 0h11v11H12z"
                      opacity="0.6"
                    />
                    <path
                      fill="currentColor"
                      d="M0 12h11v11H0z"
                      opacity="0.6"
                    />
                    <path
                      fill="currentColor"
                      d="M12 12h11v11H12z"
                      opacity="0.4"
                    />
                  </svg>
                  <span className="sr-only">Login with Microsoft</span>
                </Button>
                <Button variant="outline" type="button" className="h-10">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    viewBox="0 0 24 24"
                    className="size-5"
                  >
                    <path
                      d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"
                      fill="currentColor"
                    />
                  </svg>
                  <span className="sr-only">Login with GitHub</span>
                </Button>
              </Field>

              <FieldDescription className="text-center">
                Don&apos;t have an account?{" "}
                <Link
                  href="/register"
                  className="font-medium text-primary underline-offset-4 hover:underline"
                >
                  Sign up
                </Link>
              </FieldDescription>
            </FieldGroup>
          </form>

          <div className="relative hidden bg-muted md:block">
            <div className="absolute inset-0 flex items-center justify-center p-8">
              <ThreatIntelIllustration className="max-w-[280px] dark:opacity-80" />
            </div>
          </div>
        </CardContent>
      </Card>

      <FieldDescription className="px-6 text-center">
        By clicking continue, you agree to our{" "}
        <a href="#" className="underline underline-offset-4 hover:text-primary">
          Terms of Service
        </a>{" "}
        and{" "}
        <a href="#" className="underline underline-offset-4 hover:text-primary">
          Privacy Policy
        </a>
        .
      </FieldDescription>
    </motion.div>
  );
}
