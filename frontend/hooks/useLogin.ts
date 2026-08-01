import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { login } from "@/lib/api";
import { useAuthStore } from "@/stores/auth-store";
import type { LoginRequest } from "@/types";

export function useLogin() {
  const router = useRouter();
  const setSession = useAuthStore((s) => s.setSession);

  return useMutation({
    mutationFn: (payload: LoginRequest) => login(payload),
    onSuccess: (data) => {
      setSession(data.token, data.user);
      router.push("/");
    },
  });
}
