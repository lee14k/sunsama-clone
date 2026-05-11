import { createFileRoute } from "@tanstack/react-router";

export const Route = createFileRoute("/login")({
  component: LoginPage,
});

function LoginPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-bg">
      <div className="w-full max-w-sm rounded-2xl bg-surface p-8 shadow-sm">
        <h1 className="mb-6 text-2xl font-semibold">Sign in</h1>
        <a
          href="/auth/google/login"
          className="block w-full rounded-md bg-ink px-4 py-2 text-center font-medium text-bg hover:opacity-90"
        >
          Continue with Google
        </a>
      </div>
    </main>
  );
}
