"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm, Controller } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { motion } from "motion/react";
import { User, Mail, Lock, ShieldCheck, Eye } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { FloatingInput } from "../components/floating-input";
import { PasswordInput } from "../components/password-input";
import { registerSchema, type RegisterFormValues } from "../schemas";
import { useRegister, useLogin } from "../hooks";
import { ApiClientError } from "../api";

const roles = [
  {
    value: "analyst" as const,
    label: "Analyst",
    description: "Analyze threats, create reports",
    icon: ShieldCheck,
  },
  {
    value: "viewer" as const,
    label: "Viewer",
    description: "Read-only access to intelligence",
    icon: Eye,
  },
];

export function RegisterForm() {
  const router = useRouter();
  const registerMutation = useRegister();
  const loginMutation = useLogin();

  const {
    register,
    handleSubmit,
    control,
    formState: { errors, touchedFields },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      full_name: "",
      email: "",
      password: "",
      confirm_password: "",
      role: "analyst",
    },
    mode: "onTouched",
  });

  const isPending = registerMutation.isPending || loginMutation.isPending;

  const onSubmit = handleSubmit(async (data) => {
    try {
      await registerMutation.mutateAsync({
        email: data.email,
        password: data.password,
        full_name: data.full_name,
        role: data.role,
      });
      // Auto-login after successful registration
      await loginMutation.mutateAsync({
        email: data.email,
        password: data.password,
      });
      toast.success("Account created", {
        description: "Welcome to the platform!",
      });
      router.replace("/dashboard");
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message || "Registration failed"
          : "Something went wrong";
      toast.error("Registration failed", { description: message });
    }
  });

  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
      className="w-full max-w-md"
    >
      <div className="rounded-2xl border border-border/60 bg-card p-8 shadow-xl shadow-black/5 dark:shadow-black/20">
        {/* Header */}
        <div className="mb-8 text-center">
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{
              type: "spring",
              stiffness: 260,
              damping: 20,
              delay: 0.15,
            }}
            className="mx-auto mb-4 flex size-14 items-center justify-center rounded-xl bg-primary/10 text-primary"
          >
            <ShieldCheck className="size-7" />
          </motion.div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Create your account
          </h1>
          <p className="mt-1.5 text-sm text-muted-foreground">
            Join the threat intelligence platform
          </p>
        </div>

        {/* Form */}
        <form onSubmit={onSubmit} className="space-y-4" noValidate>
          <FloatingInput
            label="Full name"
            autoComplete="name"
            icon={<User className="size-4" />}
            error={errors.full_name?.message}
            touched={touchedFields.full_name}
            {...register("full_name")}
          />

          <FloatingInput
            label="Email address"
            type="email"
            autoComplete="email"
            icon={<Mail className="size-4" />}
            error={errors.email?.message}
            touched={touchedFields.email}
            {...register("email")}
          />

          <PasswordInput
            label="Password"
            autoComplete="new-password"
            icon={<Lock className="size-4" />}
            error={errors.password?.message}
            touched={touchedFields.password}
            {...register("password")}
          />

          <PasswordInput
            label="Confirm password"
            autoComplete="new-password"
            icon={<Lock className="size-4" />}
            error={errors.confirm_password?.message}
            touched={touchedFields.confirm_password}
            {...register("confirm_password")}
          />

          {/* Role selector */}
          <Controller
            name="role"
            control={control}
            render={({ field }) => (
              <div className="space-y-1">
                <p className="px-1 text-xs font-medium text-muted-foreground">
                  Select your role
                </p>
                <div className="grid grid-cols-2 gap-3">
                  {roles.map((role) => {
                    const isSelected = field.value === role.value;
                    const Icon = role.icon;
                    return (
                      <button
                        key={role.value}
                        type="button"
                        onClick={() => field.onChange(role.value)}
                        className={`flex flex-col items-center gap-1.5 rounded-lg border-2 p-3 text-center transition-all ${
                          isSelected
                            ? "border-primary bg-primary/5 text-primary"
                            : "border-border bg-card text-muted-foreground hover:border-ring/50 hover:text-foreground"
                        }`}
                      >
                        <Icon className="size-5" />
                        <span className="text-sm font-semibold">
                          {role.label}
                        </span>
                        <span className="text-[11px] leading-tight opacity-70">
                          {role.description}
                        </span>
                      </button>
                    );
                  })}
                </div>
                {errors.role?.message && (
                  <p className="px-1 text-xs font-medium text-destructive">
                    {errors.role.message}
                  </p>
                )}
              </div>
            )}
          />

          <Button
            type="submit"
            disabled={isPending}
            className="h-11 w-full text-sm font-semibold"
          >
            {isPending ? (
              <>
                <Spinner className="mr-2 size-4" />
                Creating account…
              </>
            ) : (
              "Create account"
            )}
          </Button>
        </form>

        {/* Footer */}
        <p className="mt-6 text-center text-sm text-muted-foreground">
          Already have an account?{" "}
          <Link
            href="/login"
            className="font-medium text-primary underline-offset-4 hover:underline"
          >
            Sign in
          </Link>
        </p>
      </div>
    </motion.div>
  );
}
