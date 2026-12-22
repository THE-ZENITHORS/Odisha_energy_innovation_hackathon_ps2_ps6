import { useState } from "react";
import { ArrowLeft, ArrowRight, Camera, Check, FileText, MapPin, ShieldAlert, UploadCloud, X } from "lucide-react";
import { CATEGORY_LABELS } from "../constants.js";

const INITIAL_FORM = {
  title: "",
  description: "",
  category: "other",
  subcategory: "",
  consumer_name: "",
  contact_phone: "",
  district: "",
  locality: "",
  address: "",
  postal_code: "",
};

export default function ComplaintForm({ onCancel, onSubmit }) {
  const [form, setForm] = useState(INITIAL_FORM);
  const [file, setFile] = useState(null);
  const [fileError, setFileError] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function update(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  function selectFile(event) {
    const selected = event.target.files?.[0];
    setFileError("");
    if (!selected) return;
    if (selected.size > 10 * 1024 * 1024) {
      setFileError("Please choose a file smaller than 10 MB.");
      event.target.value = "";
      return;
    }
    if (!["image/jpeg", "image/png", "image/webp", "application/pdf"].includes(selected.type)) {
      setFileError("Choose a JPG, PNG, WebP image or PDF document.");
      event.target.value = "";
      return;
    }
    setFile(selected);
  }

  async function submit(event) {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const complaint = await onSubmit(form, file);
      if (!complaint) return;
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="form-page">
      <button className="back-link" onClick={onCancel}><ArrowLeft size={16} /> Back to overview</button>
      <div className="form-intro">
        <span className="section-kicker">WE’RE HERE TO HELP</span>
        <h1>Tell us what happened.</h1>
        <p>Share a few details so your local service team can understand and respond.</p>
      </div>
      <div className="form-layout">
        <form className="complaint-form panel" onSubmit={submit}>
          {error && <div className="form-error">{error}</div>}
          <div className="form-section-title"><span className="number-badge">01</span><div><h2>Your concern</h2><p>Describe the electricity issue you are experiencing.</p></div></div>
          <label>Short title<input name="title" value={form.title} onChange={update} placeholder="e.g. Power cut in our neighbourhood" required maxLength={140} /></label>
          <label>Complaint type<select name="category" value={form.category} onChange={update}>{Object.entries(CATEGORY_LABELS).map(([key, label]) => <option value={key} key={key}>{label}</option>)}</select></label>
          <label>What happened?<textarea name="description" value={form.description} onChange={update} placeholder="Tell us when the issue started and how it is affecting you…" rows={5} required maxLength={5000} /><span className="field-hint">{form.description.length}/5000 characters</span></label>

          <div className="form-section-title section-spaced"><span className="number-badge">02</span><div><h2>Where can we find you?</h2><p>Your location helps the right local team respond.</p></div></div>
          <div className="form-grid">
            <label>District<input name="district" value={form.district} onChange={update} placeholder="e.g. Khordha" required maxLength={80} /></label>
            <label>Locality or village<input name="locality" value={form.locality} onChange={update} placeholder="Area name" required maxLength={120} /></label>
          </div>
          <label>Full address<input name="address" value={form.address} onChange={update} placeholder="House number, street, landmark" required maxLength={240} /></label>
          <div className="form-grid">
            <label>PIN code<input name="postal_code" inputMode="numeric" pattern="[0-9]{6}" value={form.postal_code} onChange={update} placeholder="6-digit PIN code" required /></label>
            <label>Contact phone<input name="contact_phone" type="tel" inputMode="tel" value={form.contact_phone} onChange={update} placeholder="+91 98765 43210" required /></label>
          </div>
          <label>Your name<input name="consumer_name" value={form.consumer_name} onChange={update} placeholder="Name for the service team" required maxLength={120} /></label>

          <div className="form-section-title section-spaced"><span className="number-badge">03</span><div><h2>Add a photo or document <span className="optional-label">optional</span></h2><p>A picture can help the team understand the issue faster.</p></div></div>
          <label className="upload-zone">
            <input type="file" accept="image/jpeg,image/png,image/webp,application/pdf" onChange={selectFile} />
            {file ? <><span className="upload-icon uploaded"><Check size={21} /></span><strong>{file.name}</strong><small>{(file.size / 1024 / 1024).toFixed(2)} MB · Ready to attach</small><span className="remove-file" onClick={(event) => { event.preventDefault(); setFile(null); }}>Remove file <X size={13} /></span></> : <><span className="upload-icon"><UploadCloud size={21} /></span><strong>Tap to add a file</strong><small>Photo or PDF · Up to 10 MB</small></>}
          </label>
          {fileError && <p className="field-error">{fileError}</p>}

          <div className="form-footer"><span><ShieldAlert size={16} /> New complaints are reviewed by a service officer.</span><button className="button button-primary" disabled={submitting}>{submitting ? "Submitting…" : "Submit complaint"} <ArrowRight size={16} /></button></div>
        </form>
        <aside className="form-aside">
          <div className="aside-card location-card"><span className="aside-icon"><MapPin size={19} /></span><h3>Location matters</h3><p>Your district and address help us connect this request with the right local service team.</p><div className="map-illustration"><div className="map-road road-one" /><div className="map-road road-two" /><div className="map-pin"><MapPin size={20} fill="currentColor" /></div><span className="map-label">ODISHA</span></div></div>
          <div className="aside-card"><span className="aside-icon peach"><FileText size={19} /></span><h3>What happens next?</h3><ul className="next-steps"><li><span>1</span><div><strong>We register your concern</strong><small>You’ll get a unique tracking ID.</small></div></li><li><span>2</span><div><strong>A service officer reviews it</strong><small>The right local team is identified.</small></div></li><li><span>3</span><div><strong>Follow updates in your account</strong><small>See status changes as they happen.</small></div></li></ul></div>
          <div className="safety-note"><Camera size={17} /><p><strong>Safety first</strong><br />Stay clear of damaged wires or electrical equipment. Contact your local emergency service if there is immediate danger.</p></div>
        </aside>
      </div>
    </section>
  );
}
