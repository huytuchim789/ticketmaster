"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useReserveTickets } from "@/hooks/useReserveTickets";
import { useSeatSelection } from "@/stores/seat-selection";
import type { Seat } from "@/types";

const schema = z.object({
  customerName: z.string().min(2, "Please enter your name."),
  customerEmail: z.string().email("Please enter a valid email."),
});

type FormValues = z.infer<typeof schema>;

export function CheckoutForm({
  eventId,
  seats,
}: {
  eventId: string;
  seats: Seat[];
}) {
  const router = useRouter();
  const reserve = useReserveTickets(eventId);
  const clear = useSeatSelection((s) => s.clear);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
  });

  const onSubmit = async (values: FormValues) => {
    try {
      const booking = await reserve.mutateAsync({
        seatIds: seats.map((s) => s.id),
        customerName: values.customerName,
        customerEmail: values.customerEmail,
      });
      clear();
      router.push(`/booking/${booking.id}`);
    } catch {
      toast.error("Could not reserve those seats. They may have just been taken.");
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div>
        <label htmlFor="name" className="mb-1 block text-sm font-medium text-slate-700">
          Full name
        </label>
        <Input id="name" placeholder="Your name" {...register("customerName")} />
        {errors.customerName && (
          <p className="mt-1 text-xs text-red-600">{errors.customerName.message}</p>
        )}
      </div>

      <div>
        <label htmlFor="email" className="mb-1 block text-sm font-medium text-slate-700">
          Email
        </label>
        <Input
          id="email"
          type="email"
          placeholder="you@example.com"
          {...register("customerEmail")}
        />
        {errors.customerEmail && (
          <p className="mt-1 text-xs text-red-600">{errors.customerEmail.message}</p>
        )}
      </div>

      <Button type="submit" size="lg" className="w-full" loading={reserve.isPending}>
        Reserve {seats.length} seat{seats.length > 1 ? "s" : ""}
      </Button>
    </form>
  );
}
