/**
 * The Aweh mark: an open book with a honey/amber beacon circle above it.
 * Pine green book, honey accent beacon. Reused at multiple sizes and on
 * both light (paper) and dark (pine) surfaces.
 */

export function BookBeacon({ size = 28, bookColor = "#1E5C45", beaconColor = "#C8842B", className = "" }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <circle cx="32" cy="13" r="6" fill={beaconColor} />
      <path
        d="M32 26C27 22.5 21 22 15 23.2C13.8 23.45 13 24.5 13 25.75V46.4C13 47.9 14.4 49 15.85 48.7C21.2 47.6 26.8 48 32 51C37.2 48 42.8 47.6 48.15 48.7C49.6 49 51 47.9 51 46.4V25.75C51 24.5 50.2 23.45 49 23.2C43 22 37 22.5 32 26Z"
        stroke={bookColor}
        strokeWidth="3"
        strokeLinejoin="round"
        fill="none"
      />
      <path d="M32 26V51" stroke={bookColor} strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}

/**
 * A circular avatar form of the mark — pine background with a honey beacon,
 * white book. Used for the assistant message avatar and header icon.
 */
export function BookBeaconAvatar({ size = 32, className = "" }) {
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-pill bg-pine-500 ${className}`}
      style={{ width: size, height: size }}
    >
      <svg
        width={size * 0.62}
        height={size * 0.62}
        viewBox="0 0 64 64"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <circle cx="32" cy="13" r="6.5" fill="#C8842B" />
        <path
          d="M32 26C27 22.5 21 22 15 23.2C13.8 23.45 13 24.5 13 25.75V46.4C13 47.9 14.4 49 15.85 48.7C21.2 47.6 26.8 48 32 51C37.2 48 42.8 47.6 48.15 48.7C49.6 49 51 47.9 51 46.4V25.75C51 24.5 50.2 23.45 49 23.2C43 22 37 22.5 32 26Z"
          stroke="#FFFDF9"
          strokeWidth="3.2"
          strokeLinejoin="round"
          fill="none"
        />
        <path d="M32 26V51" stroke="#FFFDF9" strokeWidth="3.2" strokeLinecap="round" />
      </svg>
    </span>
  );
}

/**
 * Full lockup: icon + "aweh" wordmark. `variant` controls color treatment for
 * light vs. pine (dark) backgrounds.
 */
export function Logo({ size = 28, variant = "light", showWordmark = true, className = "" }) {
  const onPine = variant === "pine";
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      {onPine ? (
        <BookBeacon size={size} bookColor="#FFFDF9" beaconColor="#C8842B" />
      ) : (
        <BookBeacon size={size} bookColor="#1E5C45" beaconColor="#C8842B" />
      )}
      {showWordmark && (
        <span
          className="wordmark lowercase leading-none"
          style={{
            fontSize: size * 0.82,
            color: onPine ? "#FFFDF9" : "#1E5C45",
          }}
        >
          aweh
        </span>
      )}
    </span>
  );
}
