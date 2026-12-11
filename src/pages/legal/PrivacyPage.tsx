import LegalLayout, { Section } from './LegalLayout';

export default function PrivacyPage() {
  return (
    <LegalLayout title="Privacy policy" updated="9 December 2026">
      <Section title="Who we are">
        <p>
          ProntoVoilà is operated by [controller legal name and registered address, to be confirmed]. For privacy
          questions contact [privacy contact email, to be confirmed].
        </p>
      </Section>

      <Section title="What we hold about you">
        <ul>
          <li><strong>Account:</strong> your email address and a password, stored only as a one-way hash (Argon2id). We never store the password itself.</li>
          <li><strong>Sign-in sessions:</strong> a session identifier stored only as a hash, the time it expires, and the IP address and browser type used when you signed in.</li>
          <li><strong>Forms you add:</strong> the file you upload, its file name and size, and the field names and page numbers detected in it.</li>
          <li><strong>Values you type into forms:</strong> stored encrypted in our database.</li>
          <li><strong>Activity record:</strong> a record of account actions (sign-up, sign-in, sign-out, upload, save, export, delete) with your account, the IP address and the time.</li>
          <li><strong>Failed sign-in attempts:</strong> the email address entered and the time, used to limit repeated guessing.</li>
        </ul>
        <p>We do not use analytics, advertising or tracking technologies. See our cookie notice.</p>
      </Section>

      <Section title="Why we use it">
        <ul>
          <li>To provide the service you asked for: keeping your account, your forms and the values you enter (contract, Article 6(1)(b) GDPR).</li>
          <li>To keep the service secure, prevent abuse and keep an activity record (legitimate interests, Article 6(1)(f) GDPR).</li>
        </ul>
        <p>The current version of the service does not send your data to any AI model.</p>
      </Section>

      <Section title="Who receives your data">
        <p>
          Your data is processed by the hosting and infrastructure providers that run ProntoVoilà. [List of processors, with
          their country of processing, to be completed before launch.]
        </p>
        <p>[Any transfer outside the European Economic Area and the safeguards used, to be confirmed with the hosting region.]</p>
      </Section>

      <Section title="How long we keep it">
        <ul>
          <li><strong>Forms and the values you enter:</strong> kept until you delete the form. Deleting a form removes the record, its values and the stored file.</li>
          <li><strong>Sign-in sessions:</strong> expire after 7 days, or earlier when you sign out.</li>
          <li><strong>Failed sign-in attempts and the activity record:</strong> [retention period, to be decided].</li>
          <li><strong>Backups:</strong> [backup retention, to be decided once hosting is chosen].</li>
        </ul>
      </Section>

      <Section title="Your rights">
        <p>You have the right to access, correct, delete, restrict or object to the processing of your data, and to receive it in a portable form. You can also complain to a data protection authority. See the GDPR page for how to use these rights.</p>
        <p>Available today: you can delete any of your forms from within the app. Not yet available: downloading all of your data, and deleting your whole account. Until those exist, send requests to [privacy contact email].</p>
      </Section>

      <Section title="Children">
        <p>[Minimum age for using ProntoVoilà, to be confirmed.]</p>
      </Section>

      <Section title="Changes to this policy">
        <p>When we change this policy we will update the date at the top of this page. [How users are told about material changes, to be decided.]</p>
      </Section>
    </LegalLayout>
  );
}
