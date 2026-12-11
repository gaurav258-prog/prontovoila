import LegalLayout, { Section } from './LegalLayout';

export default function TermsPage() {
  return (
    <LegalLayout title="Terms of use" updated="9 December 2026">
      <Section title="What ProntoVoilà is">
        <p>
          ProntoVoilà is a tool that reads the fields in a form you upload, lets you fill them in, and exports a filled
          PDF for fillable PDF forms. It does not check that a form is correct, and it does not give legal, tax or
          translation advice. It is not a translation agency, a tax adviser or a law firm.
        </p>
      </Section>

      <Section title="Your account">
        <p>You are responsible for keeping your password safe and for everything done from your account. Tell us at [contact email] if you think someone else has used it.</p>
      </Section>

      <Section title="Your documents">
        <ul>
          <li>You must have the right to upload the files you add.</li>
          <li>You keep ownership of your files and the values you enter. You allow us to store and process them only to provide the service to you.</li>
          <li>Check every filled form before you send or sign it. An authority or organisation may reject a form for reasons we cannot see.</li>
        </ul>
      </Section>

      <Section title="Acceptable use">
        <p>Do not use ProntoVoilà to upload content you have no right to use, to attack or test the security of the service without permission, or to interfere with other users.</p>
      </Section>

      <Section title="No guarantee">
        <p>The service is provided as it is. [Warranty and liability wording, to be drafted and reviewed by a lawyer. Statutory consumer rights are not affected.]</p>
      </Section>

      <Section title="Ending your use">
        <p>You can delete individual forms at any time. [How accounts are closed, to be decided together with account deletion.]</p>
      </Section>

      <Section title="Governing law">
        <p>[Governing law and place of jurisdiction, to be confirmed.]</p>
      </Section>

      <Section title="Changes">
        <p>We may change these terms. [How users are told, and what happens if they do not accept, to be decided.]</p>
      </Section>
    </LegalLayout>
  );
}
