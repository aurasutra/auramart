import { Link } from "react-router-dom";

const sections = [
  {
    heading: "1. Information We Collect & Lawful Basis (DPDP Act 2023)",
    content:
      "We collect personal data you provide when using AuraMart, including your name, email address, phone number, delivery addresses, order history, and product reviews. When you choose to use optional voice product search, your device microphone records audio only while you hold/tap voice search and sends it solely to transcribe your product query. Under the Digital Personal Data Protection (DPDP) Act, 2023, we process your personal data based on your explicit consent or to fulfill orders you place.",
  },
  {
    heading: "2. How We Use Your Information",
    content:
      "Your information is used to authenticate your account, process and deliver orders, handle Razorpay or Cash-on-Delivery (COD) payments, manage wishlists and carts, process refunds/cancellations, and provide customer support. AuraMart is a physical-goods commerce platform and does not provide medical diagnosis or clinical advice. We do not sell your personal data.",
  },
  {
    heading: "3. Marketplace Intermediary Notice (Section 79 IT Act)",
    content:
      "AuraMart operates as a digital marketplace and intermediary under Section 2(1)(w) and Section 79 of the Information Technology Act, 2000 and the Consumer Protection (E-Commerce) Rules, 2020. Transactions, product quality, fulfillment, warranties, and statutory product compliance are strictly between the independent Vendor/Seller and the Buyer.",
  },
  {
    heading: "4. Cookies, Local Storage & Session Tokens",
    content:
      "Our web storefront uses strictly necessary cookies and browser storage for authentication, cart, and wishlist persistence, while our mobile app uses encrypted device storage (Expo SecureStore) for authentication tokens. We do not use third-party advertising or behavioral tracking cookies.",
  },
  {
    heading: "3. Data Storage, Processors & Cross-Border Transfers",
    content:
      "Our primary AuraMart user, catalog, and order databases are hosted in India (Supabase, Mumbai region — ap-south-1), and payments are processed in India by Razorpay. We use Clerk for authentication and cloud hosting providers for API/web delivery, which may process limited account or routing metadata outside India under contractual safeguards and in compliance with Section 16 of the DPDP Act, 2023.",
  },
  {
    heading: "4. Data Retention",
    content:
      "We retain your account profile, saved addresses, cart, and wishlist while your account is active. Order, invoice, payment, and refund records are retained for 8 years to comply with Indian GST, tax, and accounting laws.",
  },
  {
    heading: "5. Children's Data",
    content:
      "AuraMart is not intended for individuals under 18 years of age without verifiable parental or guardian consent under Section 9 of the DPDP Act, 2023. We do not knowingly track or target advertising at children.",
  },
  {
    heading: "6. Your Rights & Account Deletion",
    content:
      "Under the DPDP Act, 2023, you have the right to access, correct, or erase your personal data, withdraw consent, and nominate a representative. You can delete your account inside the AuraMart mobile app (Profile -> Delete Account) or via our Account Deletion page (/delete-account), or by emailing support@aurasutra.org. Cart, wishlist, saved addresses, and your Clerk login are deleted immediately; order records required for tax compliance are retained in de-identified form.",
  },
  {
    heading: "7. Security & Breach Notification",
    content:
      "We follow reasonable security practices under Section 43A of the Information Technology Act, 2000 and the IT Rules, 2011, including TLS encryption in transit and server-side JWT verification. In the event of a personal data breach, we will notify the Data Protection Board of India and affected users as required under the DPDP Act, 2023.",
  },
  {
    heading: "8. Grievance Officer (India)",
    content:
      "In compliance with the Information Technology Act, 2000, the Consumer Protection (E-Commerce) Rules, 2020, and the DPDP Act, 2023, privacy or consumer grievances may be addressed to our Grievance Officer (Jurisdiction: Chhattisgarh, India) at grievance@aurasutra.org (or support@aurasutra.org). We acknowledge complaints within 48 hours and resolve them within 30 days.",
  },
];

export default function PrivacyPolicy() {
  return (
    <div style={{ maxWidth: 820, margin: "0 auto", padding: "48px 20px", fontFamily: "system-ui, sans-serif", color: "#1f2937" }}>
      <h1 style={{ fontSize: 32, fontWeight: 700, marginBottom: 8 }}>Privacy Policy — AuraMart</h1>
      <p style={{ color: "#6b7280", fontSize: 14, marginBottom: 28 }}>Last updated on 22-12-2026</p>
      <p style={{ lineHeight: 1.7, marginBottom: 28 }}>
        At AuraMart (part of the AuraSutra ecosystem), we respect your privacy and process your personal data in accordance with Indian data protection laws.
      </p>
      <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
        {sections.map((s) => (
          <section key={s.heading} style={{ background: "#f9fafb", border: "1px solid #e5e7eb", borderRadius: 12, padding: 20 }}>
            <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 8, color: "#111827" }}>{s.heading}</h2>
            <p style={{ lineHeight: 1.65, fontSize: 15, color: "#374151", margin: 0 }}>{s.content}</p>
          </section>
        ))}
      </div>
      <div style={{ marginTop: 32, display: "flex", gap: 16, fontSize: 14 }}>
        <Link to="/delete-account" style={{ color: "#047857", fontWeight: 600 }}>Account Deletion</Link>
        <Link to="/" style={{ color: "#047857", fontWeight: 600 }}>Back to Home</Link>
      </div>
    </div>
  );
}
