import { Link } from "react-router-dom";

export default function DeleteAccount() {
  return (
    <div style={{ maxWidth: 720, margin: "0 auto", padding: "48px 20px", fontFamily: "system-ui, sans-serif", color: "#1f2937" }}>
      <h1 style={{ fontSize: 30, fontWeight: 700, marginBottom: 12 }}>AuraMart — Account Deletion</h1>
      <p style={{ lineHeight: 1.7, color: "#4b5563", marginBottom: 24 }}>
        You can permanently delete your AuraMart account directly inside the mobile app or by requesting deletion via email.
      </p>

      <section style={{ background: "#f9fafb", border: "1px solid #e5e7eb", borderRadius: 12, padding: 20, marginBottom: 16 }}>
        <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 8 }}>1. Delete Inside the AuraMart Mobile App</h2>
        <ol style={{ paddingLeft: 20, lineHeight: 1.7, margin: 0, fontSize: 15 }}>
          <li>Open AuraMart and sign in.</li>
          <li>Go to the <strong>Profile</strong> tab.</li>
          <li>Tap <strong>Delete Account</strong> and confirm.</li>
        </ol>
      </section>

      <section style={{ background: "#ffffff", border: "1px solid #e5e7eb", borderRadius: 12, padding: 20, marginBottom: 16 }}>
        <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 8 }}>2. Request Deletion via Email</h2>
        <p style={{ lineHeight: 1.65, fontSize: 15, margin: 0 }}>
          Email{" "}
          <a href="mailto:support@aurasutra.org?subject=Account%20Deletion%20Request%20-%20AuraMart" style={{ color: "#047857", fontWeight: 600 }}>
            support@aurasutra.org
          </a>{" "}
          from your registered email address with the subject <strong>Account Deletion Request - AuraMart</strong>. Verified requests are completed within 7 business days.
        </p>
      </section>

      <section style={{ fontSize: 14, lineHeight: 1.65, color: "#4b5563" }}>
        <p><strong>Deleted immediately:</strong> Clerk authentication login, cart, wishlist, saved addresses, and personal contact profile.</p>
        <p><strong>Lawfully retained:</strong> De-identified order, invoice, and payment/refund records are retained for 8 years under Indian tax and accounting laws.</p>
      </section>

      <div style={{ marginTop: 28, fontSize: 14 }}>
        <Link to="/privacy-policy" style={{ color: "#047857", fontWeight: 600 }}>View AuraMart Privacy Policy</Link>
      </div>
    </div>
  );
}
