type Props = { size?: number };

export default function Logo({ size = 32 }: Props) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden="true" className="logo">
      <rect width="40" height="40" rx="11" fill="var(--brand-800)" />
      <path d="M20 31C20 31 11 26 11 17.5C11 12.8 15 10 20 10C25 10 29 12.8 29 17.5C29 26 20 31 20 31Z" fill="#ffffff" fillOpacity="0.95" />
      <path d="M20 31V13" stroke="var(--brand-800)" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M20 21L24.5 17.5M20 24.5L15.5 21" stroke="var(--brand-800)" strokeWidth="1.6" strokeLinecap="round" />
      <circle cx="30.5" cy="10.5" r="3.4" fill="var(--accent-500)" />
    </svg>
  );
}
