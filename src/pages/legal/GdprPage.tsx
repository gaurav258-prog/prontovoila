import LegalLayout, { Section } from './LegalLayout';

export default function GdprPage() {
  return (
    <LegalLayout title="Your data rights (GDPR)" updated="9 December 2026">
      <Section title="Your rights">
        <ul>
          <li><strong>Access:</strong> to know what we hold about you and get a copy.</li>
          <li><strong>Rectification:</strong> to have wrong data corrected. You can correct the values in your forms yourself.</li>
          <li><strong>Erasure:</strong> to have your data deleted. You can delete any form in the app now.</li>
          <li><strong>Restriction and objection:</strong> to limit or object to how we use your data.</li>
          <li><strong>Portability:</strong> to receive your data in a machine-readable form.</li>
          <li><strong>Complaint:</strong> to lodge a complaint with a data protection authority. [Name of the lead supervisory authority, to be confirmed.]</li>
        </ul>
      </Section>

      <Section title="How to use them">
        <p>
          Email [privacy contact email, to be confirmed] from the address on your account. We will confirm your identity
          before we act and reply within one month, as Article 12 GDPR requires.
        </p>
        <p>
          Not yet built: a self-service data download and account deletion. Until they are, these requests are handled by
          hand.
        </p>
      </Section>

      <Section title="Data protection officer">
        <p>[Data protection officer contact, or a statement that none is required, to be confirmed.]</p>
      </Section>

      <Section title="Records of processing">
        <p>[Records of processing, data protection impact assessment and processor agreements, to be completed before launch.]</p>
      </Section>
    </LegalLayout>
  );
}
