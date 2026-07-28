export default function BookingPage({ params }: { params: { bookingId: string } }) {
  return <div>Booking {params.bookingId}</div>;
}
