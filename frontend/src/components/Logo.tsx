/** Logo de l'application : personne assise (posture) + capteur de suivi. */
export default function Logo({ size = 36 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" role="img" aria-label="Smart Office Assistant">
      <defs>
        <linearGradient id="logo-grad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#8B5CF6" />
          <stop offset="1" stopColor="#D946EF" />
        </linearGradient>
      </defs>
      <rect width="40" height="40" rx="12" fill="url(#logo-grad)" />
      <circle cx="20" cy="14" r="3.6" fill="#fff" />
      <path d="M13 28v-4a7 7 0 0 1 14 0v4" fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" />
      <path d="M8.5 30.5h23" stroke="#fff" strokeOpacity=".5" strokeWidth="2" strokeLinecap="round" />
      <circle cx="30.5" cy="10.5" r="3" fill="#22D3EE" />
    </svg>
  );
}
