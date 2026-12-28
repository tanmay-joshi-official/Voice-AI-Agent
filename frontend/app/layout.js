import "../src/styles.css";

export const metadata = {
  title: "Repair Call Simulator",
  description: "Voice AI Agent phone-call workflow simulation",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

