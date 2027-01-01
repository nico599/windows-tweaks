// node_modules/@lit/reactive-element/css-tag.js
var I = globalThis, N = I.ShadowRoot && (I.ShadyCSS === void 0 || I.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, B = /* @__PURE__ */ Symbol(), ie = /* @__PURE__ */ new WeakMap(), M = class {
  constructor(e, t, s) {
    if (this._$cssResult$ = !0, s !== B) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = e, this.t = t;
  }
  get styleSheet() {
    let e = this.o, t = this.t;
    if (N && e === void 0) {
      let s = t !== void 0 && t.length === 1;
      s && (e = ie.get(t)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), s && ie.set(t, e));
    }
    return e;
  }
  toString() {
    return this.cssText;
  }
}, se = (r) => new M(typeof r == "string" ? r : r + "", void 0, B), F = (r, ...e) => {
  let t = r.length === 1 ? r[0] : e.reduce((s, i, a) => s + ((o) => {
    if (o._$cssResult$ === !0) return o.cssText;
    if (typeof o == "number") return o;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + o + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(i) + r[a + 1], r[0]);
  return new M(t, r, B);
}, ae = (r, e) => {
  if (N) r.adoptedStyleSheets = e.map((t) => t instanceof CSSStyleSheet ? t : t.styleSheet);
  else for (let t of e) {
    let s = document.createElement("style"), i = I.litNonce;
    i !== void 0 && s.setAttribute("nonce", i), s.textContent = t.cssText, r.appendChild(s);
  }
}, H = N ? (r) => r : (r) => r instanceof CSSStyleSheet ? ((e) => {
  let t = "";
  for (let s of e.cssRules) t += s.cssText;
  return se(t);
})(r) : r;

// node_modules/@lit/reactive-element/reactive-element.js
var { is: $e, defineProperty: we, getOwnPropertyDescriptor: ke, getOwnPropertyNames: _e, getOwnPropertySymbols: Se, getPrototypeOf: Ae } = Object, D = globalThis, re = D.trustedTypes, Ce = re ? re.emptyScript : "", Ee = D.reactiveElementPolyfillSupport, R = (r, e) => r, q = { toAttribute(r, e) {
  switch (e) {
    case Boolean:
      r = r ? Ce : null;
      break;
    case Object:
    case Array:
      r = r == null ? r : JSON.stringify(r);
  }
  return r;
}, fromAttribute(r, e) {
  let t = r;
  switch (e) {
    case Boolean:
      t = r !== null;
      break;
    case Number:
      t = r === null ? null : Number(r);
      break;
    case Object:
    case Array:
      try {
        t = JSON.parse(r);
      } catch {
        t = null;
      }
  }
  return t;
} }, oe = (r, e) => !$e(r, e), ne = { attribute: !0, type: String, converter: q, reflect: !1, useDefault: !1, hasChanged: oe };
Symbol.metadata ??= /* @__PURE__ */ Symbol("metadata"), D.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var y = class extends HTMLElement {
  static addInitializer(e) {
    this._$Ei(), (this.l ??= []).push(e);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(e, t = ne) {
    if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
      let s = /* @__PURE__ */ Symbol(), i = this.getPropertyDescriptor(e, s, t);
      i !== void 0 && we(this.prototype, e, i);
    }
  }
  static getPropertyDescriptor(e, t, s) {
    let { get: i, set: a } = ke(this.prototype, e) ?? { get() {
      return this[t];
    }, set(o) {
      this[t] = o;
    } };
    return { get: i, set(o) {
      let l = i?.call(this);
      a?.call(this, o), this.requestUpdate(e, l, s);
    }, configurable: !0, enumerable: !0 };
  }
  static getPropertyOptions(e) {
    return this.elementProperties.get(e) ?? ne;
  }
  static _$Ei() {
    if (this.hasOwnProperty(R("elementProperties"))) return;
    let e = Ae(this);
    e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
  }
  static finalize() {
    if (this.hasOwnProperty(R("finalized"))) return;
    if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(R("properties"))) {
      let t = this.properties, s = [..._e(t), ...Se(t)];
      for (let i of s) this.createProperty(i, t[i]);
    }
    let e = this[Symbol.metadata];
    if (e !== null) {
      let t = litPropertyMetadata.get(e);
      if (t !== void 0) for (let [s, i] of t) this.elementProperties.set(s, i);
    }
    this._$Eh = /* @__PURE__ */ new Map();
    for (let [t, s] of this.elementProperties) {
      let i = this._$Eu(t, s);
      i !== void 0 && this._$Eh.set(i, t);
    }
    this.elementStyles = this.finalizeStyles(this.styles);
  }
  static finalizeStyles(e) {
    let t = [];
    if (Array.isArray(e)) {
      let s = new Set(e.flat(1 / 0).reverse());
      for (let i of s) t.unshift(H(i));
    } else e !== void 0 && t.push(H(e));
    return t;
  }
  static _$Eu(e, t) {
    let s = t.attribute;
    return s === !1 ? void 0 : typeof s == "string" ? s : typeof e == "string" ? e.toLowerCase() : void 0;
  }
  constructor() {
    super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
  }
  _$Ev() {
    this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
  }
  addController(e) {
    (this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
  }
  removeController(e) {
    this._$EO?.delete(e);
  }
  _$E_() {
    let e = /* @__PURE__ */ new Map(), t = this.constructor.elementProperties;
    for (let s of t.keys()) this.hasOwnProperty(s) && (e.set(s, this[s]), delete this[s]);
    e.size > 0 && (this._$Ep = e);
  }
  createRenderRoot() {
    let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
    return ae(e, this.constructor.elementStyles), e;
  }
  connectedCallback() {
    this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
  }
  enableUpdating(e) {
  }
  disconnectedCallback() {
    this._$EO?.forEach((e) => e.hostDisconnected?.());
  }
  attributeChangedCallback(e, t, s) {
    this._$AK(e, s);
  }
  _$ET(e, t) {
    let s = this.constructor.elementProperties.get(e), i = this.constructor._$Eu(e, s);
    if (i !== void 0 && s.reflect === !0) {
      let a = (s.converter?.toAttribute !== void 0 ? s.converter : q).toAttribute(t, s.type);
      this._$Em = e, a == null ? this.removeAttribute(i) : this.setAttribute(i, a), this._$Em = null;
    }
  }
  _$AK(e, t) {
    let s = this.constructor, i = s._$Eh.get(e);
    if (i !== void 0 && this._$Em !== i) {
      let a = s.getPropertyOptions(i), o = typeof a.converter == "function" ? { fromAttribute: a.converter } : a.converter?.fromAttribute !== void 0 ? a.converter : q;
      this._$Em = i;
      let l = o.fromAttribute(t, a.type);
      this[i] = l ?? this._$Ej?.get(i) ?? l, this._$Em = null;
    }
  }
  requestUpdate(e, t, s, i = !1, a) {
    if (e !== void 0) {
      let o = this.constructor;
      if (i === !1 && (a = this[e]), s ??= o.getPropertyOptions(e), !((s.hasChanged ?? oe)(a, t) || s.useDefault && s.reflect && a === this._$Ej?.get(e) && !this.hasAttribute(o._$Eu(e, s)))) return;
      this.C(e, t, s);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(e, t, { useDefault: s, reflect: i, wrapped: a }, o) {
    s && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, o ?? t ?? this[e]), a !== !0 || o !== void 0) || (this._$AL.has(e) || (this.hasUpdated || s || (t = void 0), this._$AL.set(e, t)), i === !0 && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
  }
  async _$EP() {
    this.isUpdatePending = !0;
    try {
      await this._$ES;
    } catch (t) {
      Promise.reject(t);
    }
    let e = this.scheduleUpdate();
    return e != null && await e, !this.isUpdatePending;
  }
  scheduleUpdate() {
    return this.performUpdate();
  }
  performUpdate() {
    if (!this.isUpdatePending) return;
    if (!this.hasUpdated) {
      if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
        for (let [i, a] of this._$Ep) this[i] = a;
        this._$Ep = void 0;
      }
      let s = this.constructor.elementProperties;
      if (s.size > 0) for (let [i, a] of s) {
        let { wrapped: o } = a, l = this[i];
        o !== !0 || this._$AL.has(i) || l === void 0 || this.C(i, void 0, a, l);
      }
    }
    let e = !1, t = this._$AL;
    try {
      e = this.shouldUpdate(t), e ? (this.willUpdate(t), this._$EO?.forEach((s) => s.hostUpdate?.()), this.update(t)) : this._$EM();
    } catch (s) {
      throw e = !1, this._$EM(), s;
    }
    e && this._$AE(t);
  }
  willUpdate(e) {
  }
  _$AE(e) {
    this._$EO?.forEach((t) => t.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
  }
  _$EM() {
    this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
  }
  get updateComplete() {
    return this.getUpdateComplete();
  }
  getUpdateComplete() {
    return this._$ES;
  }
  shouldUpdate(e) {
    return !0;
  }
  update(e) {
    this._$Eq &&= this._$Eq.forEach((t) => this._$ET(t, this[t])), this._$EM();
  }
  updated(e) {
  }
  firstUpdated(e) {
  }
};
y.elementStyles = [], y.shadowRootOptions = { mode: "open" }, y[R("elementProperties")] = /* @__PURE__ */ new Map(), y[R("finalized")] = /* @__PURE__ */ new Map(), Ee?.({ ReactiveElement: y }), (D.reactiveElementVersions ??= []).push("2.1.2");

// node_modules/lit-html/lit-html.js
var J = globalThis, le = (r) => r, j = J.trustedTypes, de = j ? j.createPolicy("lit-html", { createHTML: (r) => r }) : void 0, me = "$lit$", $ = `lit$${Math.random().toFixed(9).slice(2)}$`, fe = "?" + $, Me = `<${fe}>`, S = document, O = () => S.createComment(""), U = (r) => r === null || typeof r != "object" && typeof r != "function", Z = Array.isArray, Re = (r) => Z(r) || typeof r?.[Symbol.iterator] == "function", V = `[ 	
\f\r]`, P = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, ce = /-->/g, pe = />/g, k = RegExp(`>|${V}(?:([^\\s"'>=/]+)(${V}*=${V}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), he = /'/g, ue = /"/g, be = /^(?:script|style|textarea|title)$/i, X = (r) => (e, ...t) => ({ _$litType$: r, strings: e, values: t }), d = X(1), u = X(2), Fe = X(3), A = /* @__PURE__ */ Symbol.for("lit-noChange"), f = /* @__PURE__ */ Symbol.for("lit-nothing"), ge = /* @__PURE__ */ new WeakMap(), _ = S.createTreeWalker(S, 129);
function ve(r, e) {
  if (!Z(r) || !r.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return de !== void 0 ? de.createHTML(e) : e;
}
var Pe = (r, e) => {
  let t = r.length - 1, s = [], i, a = e === 2 ? "<svg>" : e === 3 ? "<math>" : "", o = P;
  for (let l = 0; l < t; l++) {
    let c = r[l], g, m, h = -1, n = 0;
    for (; n < c.length && (o.lastIndex = n, m = o.exec(c), m !== null); ) n = o.lastIndex, o === P ? m[1] === "!--" ? o = ce : m[1] !== void 0 ? o = pe : m[2] !== void 0 ? (be.test(m[2]) && (i = RegExp("</" + m[2], "g")), o = k) : m[3] !== void 0 && (o = k) : o === k ? m[0] === ">" ? (o = i ?? P, h = -1) : m[1] === void 0 ? h = -2 : (h = o.lastIndex - m[2].length, g = m[1], o = m[3] === void 0 ? k : m[3] === '"' ? ue : he) : o === ue || o === he ? o = k : o === ce || o === pe ? o = P : (o = k, i = void 0);
    let p = o === k && r[l + 1].startsWith("/>") ? " " : "";
    a += o === P ? c + Me : h >= 0 ? (s.push(g), c.slice(0, h) + me + c.slice(h) + $ + p) : c + $ + (h === -2 ? l : p);
  }
  return [ve(r, a + (r[t] || "<?>") + (e === 2 ? "</svg>" : e === 3 ? "</math>" : "")), s];
}, z = class r {
  constructor({ strings: e, _$litType$: t }, s) {
    let i;
    this.parts = [];
    let a = 0, o = 0, l = e.length - 1, c = this.parts, [g, m] = Pe(e, t);
    if (this.el = r.createElement(g, s), _.currentNode = this.el.content, t === 2 || t === 3) {
      let h = this.el.content.firstChild;
      h.replaceWith(...h.childNodes);
    }
    for (; (i = _.nextNode()) !== null && c.length < l; ) {
      if (i.nodeType === 1) {
        if (i.hasAttributes()) for (let h of i.getAttributeNames()) if (h.endsWith(me)) {
          let n = m[o++], p = i.getAttribute(h).split($), b = /([.?@])?(.*)/.exec(n);
          c.push({ type: 1, index: a, name: b[2], strings: p, ctor: b[1] === "." ? Y : b[1] === "?" ? Q : b[1] === "@" ? G : E }), i.removeAttribute(h);
        } else h.startsWith($) && (c.push({ type: 6, index: a }), i.removeAttribute(h));
        if (be.test(i.tagName)) {
          let h = i.textContent.split($), n = h.length - 1;
          if (n > 0) {
            i.textContent = j ? j.emptyScript : "";
            for (let p = 0; p < n; p++) i.append(h[p], O()), _.nextNode(), c.push({ type: 2, index: ++a });
            i.append(h[n], O());
          }
        }
      } else if (i.nodeType === 8) if (i.data === fe) c.push({ type: 2, index: a });
      else {
        let h = -1;
        for (; (h = i.data.indexOf($, h + 1)) !== -1; ) c.push({ type: 7, index: a }), h += $.length - 1;
      }
      a++;
    }
  }
  static createElement(e, t) {
    let s = S.createElement("template");
    return s.innerHTML = e, s;
  }
};
function C(r, e, t = r, s) {
  if (e === A) return e;
  let i = s !== void 0 ? t._$Co?.[s] : t._$Cl, a = U(e) ? void 0 : e._$litDirective$;
  return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(r), i._$AT(r, t, s)), s !== void 0 ? (t._$Co ??= [])[s] = i : t._$Cl = i), i !== void 0 && (e = C(r, i._$AS(r, e.values), i, s)), e;
}
var W = class {
  constructor(e, t) {
    this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = t;
  }
  get parentNode() {
    return this._$AM.parentNode;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  u(e) {
    let { el: { content: t }, parts: s } = this._$AD, i = (e?.creationScope ?? S).importNode(t, !0);
    _.currentNode = i;
    let a = _.nextNode(), o = 0, l = 0, c = s[0];
    for (; c !== void 0; ) {
      if (o === c.index) {
        let g;
        c.type === 2 ? g = new T(a, a.nextSibling, this, e) : c.type === 1 ? g = new c.ctor(a, c.name, c.strings, this, e) : c.type === 6 && (g = new K(a, this, e)), this._$AV.push(g), c = s[++l];
      }
      o !== c?.index && (a = _.nextNode(), o++);
    }
    return _.currentNode = S, i;
  }
  p(e) {
    let t = 0;
    for (let s of this._$AV) s !== void 0 && (s.strings !== void 0 ? (s._$AI(e, s, t), t += s.strings.length - 2) : s._$AI(e[t])), t++;
  }
}, T = class r {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(e, t, s, i) {
    this.type = 2, this._$AH = f, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = s, this.options = i, this._$Cv = i?.isConnected ?? !0;
  }
  get parentNode() {
    let e = this._$AA.parentNode, t = this._$AM;
    return t !== void 0 && e?.nodeType === 11 && (e = t.parentNode), e;
  }
  get startNode() {
    return this._$AA;
  }
  get endNode() {
    return this._$AB;
  }
  _$AI(e, t = this) {
    e = C(this, e, t), U(e) ? e === f || e == null || e === "" ? (this._$AH !== f && this._$AR(), this._$AH = f) : e !== this._$AH && e !== A && this._(e) : e._$litType$ !== void 0 ? this.$(e) : e.nodeType !== void 0 ? this.T(e) : Re(e) ? this.k(e) : this._(e);
  }
  O(e) {
    return this._$AA.parentNode.insertBefore(e, this._$AB);
  }
  T(e) {
    this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
  }
  _(e) {
    this._$AH !== f && U(this._$AH) ? this._$AA.nextSibling.data = e : this.T(S.createTextNode(e)), this._$AH = e;
  }
  $(e) {
    let { values: t, _$litType$: s } = e, i = typeof s == "number" ? this._$AC(e) : (s.el === void 0 && (s.el = z.createElement(ve(s.h, s.h[0]), this.options)), s);
    if (this._$AH?._$AD === i) this._$AH.p(t);
    else {
      let a = new W(i, this), o = a.u(this.options);
      a.p(t), this.T(o), this._$AH = a;
    }
  }
  _$AC(e) {
    let t = ge.get(e.strings);
    return t === void 0 && ge.set(e.strings, t = new z(e)), t;
  }
  k(e) {
    Z(this._$AH) || (this._$AH = [], this._$AR());
    let t = this._$AH, s, i = 0;
    for (let a of e) i === t.length ? t.push(s = new r(this.O(O()), this.O(O()), this, this.options)) : s = t[i], s._$AI(a), i++;
    i < t.length && (this._$AR(s && s._$AB.nextSibling, i), t.length = i);
  }
  _$AR(e = this._$AA.nextSibling, t) {
    for (this._$AP?.(!1, !0, t); e !== this._$AB; ) {
      let s = le(e).nextSibling;
      le(e).remove(), e = s;
    }
  }
  setConnected(e) {
    this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
  }
}, E = class {
  get tagName() {
    return this.element.tagName;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  constructor(e, t, s, i, a) {
    this.type = 1, this._$AH = f, this._$AN = void 0, this.element = e, this.name = t, this._$AM = i, this.options = a, s.length > 2 || s[0] !== "" || s[1] !== "" ? (this._$AH = Array(s.length - 1).fill(new String()), this.strings = s) : this._$AH = f;
  }
  _$AI(e, t = this, s, i) {
    let a = this.strings, o = !1;
    if (a === void 0) e = C(this, e, t, 0), o = !U(e) || e !== this._$AH && e !== A, o && (this._$AH = e);
    else {
      let l = e, c, g;
      for (e = a[0], c = 0; c < a.length - 1; c++) g = C(this, l[s + c], t, c), g === A && (g = this._$AH[c]), o ||= !U(g) || g !== this._$AH[c], g === f ? e = f : e !== f && (e += (g ?? "") + a[c + 1]), this._$AH[c] = g;
    }
    o && !i && this.j(e);
  }
  j(e) {
    e === f ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
  }
}, Y = class extends E {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(e) {
    this.element[this.name] = e === f ? void 0 : e;
  }
}, Q = class extends E {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(e) {
    this.element.toggleAttribute(this.name, !!e && e !== f);
  }
}, G = class extends E {
  constructor(e, t, s, i, a) {
    super(e, t, s, i, a), this.type = 5;
  }
  _$AI(e, t = this) {
    if ((e = C(this, e, t, 0) ?? f) === A) return;
    let s = this._$AH, i = e === f && s !== f || e.capture !== s.capture || e.once !== s.once || e.passive !== s.passive, a = e !== f && (s === f || i);
    i && this.element.removeEventListener(this.name, this, s), a && this.element.addEventListener(this.name, this, e), this._$AH = e;
  }
  handleEvent(e) {
    typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
  }
}, K = class {
  constructor(e, t, s) {
    this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = s;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AI(e) {
    C(this, e);
  }
};
var Oe = J.litHtmlPolyfillSupport;
Oe?.(z, T), (J.litHtmlVersions ??= []).push("3.3.3");
var ye = (r, e, t) => {
  let s = t?.renderBefore ?? e, i = s._$litPart$;
  if (i === void 0) {
    let a = t?.renderBefore ?? null;
    s._$litPart$ = i = new T(e.insertBefore(O(), a), a, void 0, t ?? {});
  }
  return i._$AI(r), i;
};

// node_modules/lit-element/lit-element.js
var ee = globalThis, w = class extends y {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    let e = super.createRenderRoot();
    return this.renderOptions.renderBefore ??= e.firstChild, e;
  }
  update(e) {
    let t = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = ye(t, this.renderRoot, this.renderOptions);
  }
  connectedCallback() {
    super.connectedCallback(), this._$Do?.setConnected(!0);
  }
  disconnectedCallback() {
    super.disconnectedCallback(), this._$Do?.setConnected(!1);
  }
  render() {
    return A;
  }
};
w._$litElement$ = !0, w.finalized = !0, ee.litElementHydrateSupport?.({ LitElement: w });
var Ue = ee.litElementPolyfillSupport;
Ue?.({ LitElement: w });
(ee.litElementVersions ??= []).push("4.2.2");

// src/app.js
var ze = [
  { name: "Overview", icon: "home", group: "HOME" },
  { name: "Setup", icon: "sliders", group: "CONFIGURE" },
  { name: "Registry", icon: "registry", group: "SYSTEM" },
  { name: "Apps", icon: "apps", group: "SYSTEM" },
  { name: "Visual effects", icon: "visual-effects", group: "PERFORMANCE" },
  { name: "Power & sleep", icon: "power", group: "PERFORMANCE" },
  { name: "Services", icon: "services", group: "PERFORMANCE" },
  { name: "Startup", icon: "startup", group: "PERFORMANCE" },
  { name: "Cleanup", icon: "cleanup", group: "PERFORMANCE" },
  { name: "Registry backups", icon: "backup", group: "RECOVERY" },
  { name: "Audit log", icon: "audit", group: "RECOVERY" },
  { name: "About", icon: "about", group: "HELP" }
], Te = {
  Overview: "Review saved choices, planned changes, and recovery options.",
  Setup: "Choose what to preserve, then review suggested changes.",
  Registry: "Review human-readable registry changes and their technical values.",
  Apps: "Decide which installed apps to keep, protect, or remove.",
  Services: "Inspect installed Windows services without changing them.",
  "Visual effects": "Review and change Windows rendering and animation preferences.",
  "Power & sleep": "Choose the active power plan and configure inactivity timeouts.",
  Startup: "Review startup entries and reversible startup changes.",
  Cleanup: "Review and run safe Windows-owned cleanup categories.",
  "Registry backups": "Restore, export, or import registry backups.",
  "Audit log": "Review commands executed and changes recorded locally.",
  About: "Learn about the desktop application and its safety model."
}, x = [
  {
    key: "use_office_365",
    title: "Microsoft 365 and Office",
    description: "Choose whether Windows Tweaks should preserve Microsoft 365, Office apps, and the Office Hub.",
    yes: "I use Office or Microsoft 365",
    no: "I do not rely on Office here"
  },
  {
    key: "use_onedrive",
    title: "OneDrive",
    description: "OneDrive backup and folder-sync settings stay protected when you answer that you use it.",
    yes: "I use OneDrive",
    no: "I do not use OneDrive backup"
  },
  {
    key: "use_teams",
    title: "Microsoft Teams",
    description: "Tell Windows Tweaks whether Teams should remain available and keep its startup behavior.",
    yes: "I use Microsoft Teams",
    no: "I do not use Teams"
  },
  {
    key: "use_windows_search",
    title: "Windows Search",
    description: "Search protects indexing and the Windows Search service. Select this if you rely on Start, Outlook, or File Explorer search.",
    yes: "I rely on Windows Search",
    no: "Basic search is enough for me"
  },
  {
    key: "use_windows_update",
    title: "Windows Update behavior",
    description: "Choose whether Windows Tweaks should leave your current update policy alone or allow its recommended download-and-notify policy.",
    yes: "Keep my current Windows Update behavior",
    no: "Use the recommended download-and-notify policy",
    inverted: !0
  },
  {
    key: "use_copilot",
    title: "Windows Copilot",
    description: "Choose whether Windows Copilot-related settings should be protected.",
    yes: "I use Copilot",
    no: "I do not use Copilot"
  },
  {
    key: "use_xbox",
    title: "Gaming and Xbox features",
    description: "Protect Xbox services, Game Bar, and gaming features if you use them.",
    yes: "I use Xbox or Game Bar",
    no: "I do not use gaming features"
  }
];
function v(r) {
  let e = {
    home: u`<path d="m3 11 9-7 9 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-6h4v6"/>`,
    sliders: u`<path d="M6 3v18M12 3v18M18 3v18"/><circle cx="6" cy="8" r="2"/><circle cx="12" cy="15" r="2"/><circle cx="18" cy="7" r="2"/>`,
    registry: u`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M10 9v12M10 14h10"/>`,
    apps: u`<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>`,
    services: u`<circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3"/>`,
    "visual-effects": u`<rect x="3" y="4" width="18" height="14" rx="2"/><path d="M8 21h8M12 18v3M7 8l2 2-2 2M12 8h5M12 12h5"/>`,
    power: u`<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M21 10h2v4h-2M7 10v4M11 10v4M15 10v4"/>`,
    startup: u`<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4Z"/>`,
    cleanup: u`<path d="m5 20 7-7"/><path d="m10 11 7-7 4 4-7 7Z"/><path d="m15 6 4 4"/>`,
    files: u`<path d="M4 7h6l2 2h8v11H4Z"/><path d="M4 7V4h7l2 3"/>`,
    windows: u`<rect x="3" y="4" width="18" height="15" rx="2"/><path d="M12 4v15M3 11h18"/><path d="M7 7h2M15 14h2"/>`,
    trash: u`<path d="M5 7h14M8 4h8l1 3M7 7l1 14h8l1-14"/><path d="M10 10v7M14 10v7"/>`,
    sync: u`<path d="M5 8a8 8 0 0 1 14-1"/><path d="m16 3 3 4-5 1M19 16A8 8 0 0 1 5 17"/><path d="m8 21-3-4 5-1"/>`,
    crash: u`<path d="M6 3h9l4 4v14H6Z"/><path d="M15 3v5h4M9 11l6 6M15 11l-6 6"/>`,
    check: u`<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 6-7"/>`,
    warning: u`<path d="m12 3 10 18H2Z"/><path d="M12 9v5M12 18h.01"/>`,
    error: u`<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>`,
    skipped: u`<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>`,
    backup: u`<path d="M4 8a8 8 0 1 1 1 9"/><path d="M4 4v5h5"/><path d="M12 8v5l3 2"/>`,
    audit: u`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m7 8 1 1 2-3M12 8h5M7 14l1 1 2-3M12 14h5M7 19h10"/>`,
    about: u`<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><circle cx="12" cy="7" r=".8" fill="currentColor"/>`,
    github: u`<path fill="currentColor" stroke="none" d="M10.226 17.284c-2.965-.36-5.054-2.493-5.054-5.256 0-1.123.404-2.336 1.078-3.144-.292-.741-.247-2.314.09-2.965.898-.112 2.111.36 2.83 1.01.853-.269 1.752-.404 2.853-.404 1.1 0 1.999.135 2.807.382.696-.629 1.932-1.1 2.83-.988.315.606.36 2.179.067 2.942.72.854 1.101 2 1.101 3.167 0 2.763-2.089 4.852-5.098 5.234.763.494 1.28 1.572 1.28 2.807v2.336c0 .674.561 1.056 1.235.786 4.066-1.55 7.255-5.615 7.255-10.646C23.5 6.188 18.334 1 11.978 1 5.62 1 .5 6.188.5 12.545c0 4.986 3.167 9.12 7.435 10.669.606.225 1.19-.18 1.19-.786V20.63a2.9 2.9 0 0 1-1.078.224c-1.483 0-2.359-.808-2.987-2.313-.247-.607-.517-.966-1.034-1.033-.27-.023-.359-.135-.359-.27 0-.27.45-.471.898-.471.652 0 1.213.404 1.797 1.235.45.651.921.943 1.483.943.561 0 .92-.202 1.437-.719.382-.381.674-.718.944-.943"/>`,
    star: u`<path fill="currentColor" stroke="none" d="M12 .25a.75.75 0 0 1 .673.418l3.058 6.197 6.839.994a.75.75 0 0 1 .415 1.279l-4.948 4.823 1.168 6.811a.751.751 0 0 1-1.088.791L12 18.347l-6.117 3.216a.75.75 0 0 1-1.088-.79l1.168-6.812-4.948-4.823a.75.75 0 0 1 .416-1.28l6.838-.993L11.328.668A.75.75 0 0 1 12 .25Zm0 2.445L9.44 7.882a.75.75 0 0 1-.565.41l-5.725.832 4.143 4.038a.748.748 0 0 1 .215.664l-.978 5.702 5.121-2.692a.75.75 0 0 1 .698 0l5.12 2.692-.977-5.702a.748.748 0 0 1 .215-.664l4.143-4.038-5.725-.831a.75.75 0 0 1-.565-.41L12 2.694Z"/>`,
    more: u`<circle cx="12" cy="5" r="1" fill="currentColor"/><circle cx="12" cy="12" r="1" fill="currentColor"/><circle cx="12" cy="19" r="1" fill="currentColor"/>`
  };
  return u`<svg viewBox="0 0 24 24" aria-hidden="true">${e[r] || e.about}</svg>`;
}
function xe(r) {
  let e = [
    r.manifest_display_name,
    r.description,
    r.name
  ].filter(Boolean), t = String(e[0] || "App").replace(/\s+(app|preview|beta)$/i, "").replace(/^(Microsoft|Windows)\s+/i, "").trim(), s = t.split(/[\s._-]+/).filter(Boolean);
  return t.length > 24 && (t = s.slice(0, 3).join(" ")), t || r.name || "App";
}
function Ie(r) {
  return xe(r).split(/\s+/).filter(Boolean).slice(0, 2).map((e) => e[0]).join("").toUpperCase().slice(0, 2) || "A";
}
function Ne(r) {
  let e = ["#0b57d0", "#256d85", "#6d4cc3", "#a34262", "#c06b16", "#2d7d46"], t = 0;
  for (let s of r || "") t = (t << 5) - t + s.charCodeAt(0) | 0;
  return e[Math.abs(t) % e.length];
}
var te = class extends w {
  static properties = {
    page: { type: String },
    data: { type: Object },
    loading: { type: Boolean },
    error: { type: String },
    selected: { type: Object },
    palette: { type: Object },
    status: { type: String },
    updateInfo: { type: Object },
    updateChecking: { type: Boolean },
    updateInstalling: { type: Boolean },
    setupStep: { type: Number },
    setupReview: { type: Object },
    settingsOpen: { type: Boolean },
    themeMode: { type: String },
    accent: { type: String },
    appData: { type: Object },
    appDataLoading: { type: Boolean },
    appVersion: { type: String }
  };
  static styles = F`
    :host {
      --bg: #f5f7fa;
      --surface: #fff;
      --surface-soft: #edf1f6;
      --surface-high: #e4e9f0;
      --text: #202124;
      --muted: #68707d;
      --primary: #0b57d0;
      --primary-hover: #0849af;
      --primary-soft: #dce8ff;
      --danger: #b3261e;
      display: block;
      color: var(--text);
      min-height: 100vh;
      background: var(--bg);
      font-family: Inter, "Segoe UI Variable", "Segoe UI", sans-serif;
      font-size: 14px;
      letter-spacing: .005em;
    }
    :host([data-theme="dark"]) {
      --bg: #111722;
      --surface: #19212e;
      --surface-soft: #222c3a;
      --surface-high: #2a3646;
      --text: #e8edf5;
      --muted: #aeb8c7;
      --danger: #ffb4ab;
      color-scheme: dark;
    }
    :host([data-theme="dark"]) aside { border-color: #2a3544; background: #151d28; }
    :host([data-theme="dark"]) table th { background: #222c3a; }
    :host([data-theme="dark"]) td { border-color: #2d3847; }
    :host([data-theme="dark"]) tbody tr:hover { background: #202b3a; }
    :host([data-theme="dark"]) tbody tr.selected { background: #203657; }
    :host([data-theme="dark"]) .card { box-shadow: 0 1px 0 rgba(0, 0, 0, .3); }
    :host([data-theme="dark"]) button.action:not(.primary) {
      color: #dce5f1; background: #1f2a39; border-color: #43536a;
      box-shadow: 0 1px 2px rgba(0, 0, 0, .22);
    }
    :host([data-theme="dark"]) button.action:not(.primary):hover:not(:disabled) {
      color: #fff; background: #29384b; border-color: color-mix(in srgb, var(--primary) 55%, #7f8da2);
    }
    :host([data-theme="dark"]) button.action:disabled {
      color: #778497; background: #202936; border-color: #2d3847;
    }
    :host([data-theme="dark"]) input, :host([data-theme="dark"]) select {
      color: var(--text); background: #1d2735; border-color: #46556b;
    }
    :host([data-theme="dark"]) .chip {
      color: #c7d1df; background: #273342;
    }
    :host([data-theme="dark"]) .settings-button {
      color: #b9c5d5; background: #1f2a39; border-color: #43536a;
    }
    :host([data-theme="dark"]) .settings-popover,
    :host([data-theme="dark"]) .service-details,
    :host([data-theme="dark"]) .wizard,
    :host([data-theme="dark"]) .palette {
      background: var(--surface);
      box-shadow: 0 18px 48px rgba(0, 0, 0, .42);
    }
    :host([data-theme="dark"]) .update-button {
      color: #ffe4a3; background: #3c3119; border-color: #665126;
    }
    * { box-sizing: border-box; }
    button, input, select { font: inherit; }
    .shell {
      display: grid; grid-template-columns: 248px minmax(0, 1fr);
      height: 100vh; overflow: hidden;
    }
    aside {
      display: flex; flex-direction: column; padding: 22px 20px 18px;
      background: rgba(255, 255, 255, .96); border-right: 1px solid #e4e8ee;
      overflow-y: auto;
    }
    .brand-icon {
      display: block; width: 89px; height: 89px; object-fit: contain;
      margin: 0 auto 8px;
      filter: drop-shadow(0 3px 5px rgba(3, 60, 125, .12));
    }
    .brand {
      font-size: 15px; font-weight: 750; margin: 0 10px 6px;
      text-align: center;
    }
    .preview {
      align-self: center; margin: 0 10px 18px; padding: 5px 9px;
      color: var(--accent-text);
      background: linear-gradient(
        120deg,
        var(--primary-soft),
        color-mix(in srgb, var(--primary-soft) 55%, var(--surface))
      );
      border-radius: 6px;
      font-size: 11px; font-weight: 700; letter-spacing: .05em;
    }
    .github-footer {
      display: flex; justify-content: center; gap: 8px;
      margin-top: auto; padding-top: 14px; border-top: 1px solid #e4e8ee;
    }
    .github-footer button {
      width: 34px; height: 34px; display: grid; place-items: center;
      border: 0; border-radius: 9px; color: #596579;
      background: transparent; cursor: pointer;
      transition: color .16s ease, background .16s ease, transform .16s ease;
    }
    .github-footer button:hover {
      color: var(--accent-text); background: var(--primary-soft);
      transform: translateY(-1px);
    }
    .github-footer svg {
      width: 17px; height: 17px; fill: none; stroke: currentColor;
      stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;
    }
    .nav-group { margin: 8px 10px 4px; color: #78818e; font-size: 10px; letter-spacing: .08em; }
    nav button {
      width: 100%; display: flex; align-items: center; gap: 11px;
      border: 0; border-radius: 8px; padding: 9px 12px; margin: 2px 0;
      color: var(--text); background: transparent; cursor: pointer; text-align: left;
      transition: background .16s ease, color .16s ease, box-shadow .16s ease, transform .16s ease;
    }
    nav button:hover {
      background: var(--surface-high);
      box-shadow: 0 2px 7px rgba(27, 39, 57, .08);
      transform: translateY(-1px);
    }
    nav button.active {
      color: var(--accent-text);
      background: linear-gradient(
        110deg,
        var(--primary-soft),
        color-mix(in srgb, var(--primary-soft) 72%, var(--surface))
      );
    }
    nav svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    main {
      min-width: 0; min-height: 0; height: 100vh; overflow: hidden;
      padding: 32px 32px 24px; display: flex; flex-direction: column;
    }
    header { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; }
    .header-actions { position: relative; display: flex; align-items: center; gap: 8px; }
    .settings-button {
      width: 36px; height: 36px; border: 1px solid #cfd7e3; border-radius: 9px;
      display: grid; place-items: center; color: var(--muted); background: var(--surface);
      cursor: pointer; box-shadow: 0 1px 2px rgba(24, 34, 48, .05);
    }
    .settings-button svg {
      width: 18px; height: 18px; fill: none; stroke: currentColor;
      stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;
    }
    .settings-popover {
      position: absolute; right: 0; top: 44px; z-index: 30; width: 250px;
      padding: 16px; border-radius: 12px; color: var(--text); background: var(--surface);
      box-shadow: 0 16px 42px rgba(24, 34, 48, .2);
    }
    .settings-popover h3 { margin: 0 0 12px; font-size: 14px; }
    .settings-popover fieldset { border: 0; padding: 0; margin: 0 0 14px; }
    .settings-popover legend {
      margin-bottom: 7px; color: var(--muted); font-size: 11px; font-weight: 700;
      text-transform: uppercase; letter-spacing: .05em;
    }
    .theme-options, .accent-options { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
    .theme-options button {
      min-height: 34px; border: 1px solid #cfd7e3; border-radius: 7px;
      color: var(--text); background: var(--surface); cursor: pointer;
    }
    .theme-options button.active {
      color: var(--accent-text); border-color: var(--primary); background: var(--primary-soft);
    }
    .accent-options button {
      width: 34px; height: 34px; border-radius: 50%; border: 2px solid transparent;
      cursor: pointer; box-shadow: inset 0 0 0 3px var(--surface);
    }
    .accent-options button.active { border-color: var(--text); }
    h1 { margin: 0; font-size: 28px; letter-spacing: -.025em; }
    .description, .lede { color: var(--muted); line-height: 1.55; }
    .description { margin-top: 6px; }
    .status {
      margin: 22px 0 0; padding: 12px 15px; border-radius: 8px;
      background: var(--surface-soft); min-height: 44px; display: flex; align-items: center;
      border-left: 3px solid color-mix(in srgb, var(--primary) 60%, transparent);
    }
    .status.error { color: var(--danger); background: #fce8e6; }
    .section { margin-top: 28px; min-height: 0; flex: 1; overflow: auto; }
    .section h2 { margin: 0 0 8px; font-size: 18px; }
    .lede { margin: 0 0 20px; }
    .toolbar { display: flex; gap: 8px; align-items: center; margin-bottom: 14px; }
    .spacer { flex: 1; }
    button.action {
      min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px;
      padding: 8px 14px; font-weight: 600; cursor: pointer;
      color: #344054; background: var(--surface);
      box-shadow: 0 1px 2px rgba(27, 39, 57, .05);
      transition:
        box-shadow .16s ease, transform .16s ease, background .16s ease,
        border-color .16s ease, color .16s ease;
    }
    button.action.primary {
      color: #fff;
      background: linear-gradient(
        180deg,
        color-mix(in srgb, var(--primary) 92%, white),
        var(--primary-hover)
      );
      border-color: var(--primary);
      box-shadow: 0 2px 5px rgba(11, 87, 208, .2);
    }
    button.action:hover:not(:disabled) {
      color: var(--text); border-color: #aeb9c8; background: #f8faff;
      transform: translateY(-1px); box-shadow: 0 5px 13px rgba(27, 39, 57, .12);
    }
    button.action.primary:hover:not(:disabled) {
      color: #fff; background: var(--primary-hover); border-color: var(--primary-hover);
      box-shadow: 0 6px 16px rgba(11, 87, 208, .24);
    }
    button.action:active:not(:disabled) {
      transform: translateY(0); box-shadow: 0 2px 4px rgba(27, 39, 57, .1);
    }
    button.action:focus-visible {
      outline: 3px solid rgba(11, 87, 208, .24);
      outline-offset: 2px;
    }
    button.action:disabled {
      color: #929aa7; background: #e9edf3; border-color: #e1e6ed;
      cursor: default; box-shadow: none; transform: none;
    }
    .overview-grid,     .cleanup-grid, .app-grid, .visual-grid { display: grid; gap: 16px; }
    .overview-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
    .cleanup-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .app-grid { grid-template-columns: 1fr; }
    .app-store-grid {
      display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
    }
    .app-card {
      min-height: 235px; display: flex; flex-direction: column; cursor: pointer;
    }
    .app-identity { display: flex; gap: 12px; align-items: center; }
    .app-icon {
      width: 54px; height: 54px; border-radius: 13px; flex: 0 0 54px;
      display: grid; place-items: center; overflow: hidden;
      color: #fff; font-weight: 750; font-size: 17px;
      background: linear-gradient(145deg, var(--app-color), color-mix(in srgb, var(--app-color) 72%, #0b1a2d));
      box-shadow: 0 5px 14px color-mix(in srgb, var(--app-color) 25%, transparent);
    }
    .app-icon img { width: 100%; height: 100%; object-fit: contain; background: #fff; }
    .app-name { min-width: 0; }
    .app-name h3 { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-bottom: 3px; }
    .app-name small { color: var(--muted); display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .app-card .app-summary {
      margin: 13px 0 8px; color: var(--muted); font-size: 12px; line-height: 1.45;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
    }
    .app-card .app-stats { display: flex; gap: 8px; color: var(--muted); font-size: 11px; }
    .app-card .toolbar { margin: 14px 0 0; margin-top: auto; }
    .visual-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .power-plan { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }
    .power-plan select { min-width: 280px; }
    .power-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
    .power-card .power-inputs {
      display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 14px 0;
    }
    .power-card label { color: var(--muted); font-size: 11px; font-weight: 600; }
    .power-card input {
      width: 100%; min-height: 36px; margin-top: 5px;
      border: 1px solid #cfd7e3; border-radius: 8px; padding: 7px 10px;
      color: var(--text); background: var(--surface);
    }
    .card {
      background: var(--surface); border-radius: 12px; padding: 20px;
      box-shadow: 0 1px 0 rgba(24, 34, 48, .05);
      border-top: 2px solid transparent;
      transition: box-shadow .18s ease, transform .18s ease;
    }
    .card:hover {
      border-top-color: color-mix(in srgb, var(--primary) 48%, transparent);
      background: linear-gradient(
        180deg,
        var(--surface),
        color-mix(in srgb, var(--surface) 96%, var(--primary-soft))
      );
      box-shadow: 0 7px 20px rgba(24, 34, 48, .08); transform: translateY(-1px);
    }
    .card h3 { margin: 0 0 7px; font-size: 15px; }
    .card p { margin: 0; color: var(--muted); line-height: 1.5; }
    .card button { margin-top: 16px; }
    .overview-card {
      min-height: 176px; padding: 16px; display: flex; flex-direction: column;
    }
    .overview-card .overview-icon {
      width: 30px; height: 30px; display: grid; place-items: center;
      margin-bottom: 11px; color: var(--accent-text); border-radius: 8px;
      background: linear-gradient(
        145deg,
        var(--primary-soft),
        color-mix(in srgb, var(--primary-soft) 65%, var(--surface))
      );
    }
    .overview-card .overview-icon svg {
      width: 18px; height: 18px; fill: none; stroke: currentColor;
      stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;
    }
    .overview-card h3 { margin-bottom: 5px; font-size: 14px; }
    .overview-card p { font-size: 12px; line-height: 1.42; }
    .overview-card .overview-summary { color: #344054; font-weight: 600; margin-bottom: 3px; }
    .overview-card button { align-self: flex-start; margin-top: auto; }
    .row-actions { display: inline-flex; gap: 6px; }
    .row-actions .action { min-width: 78px; padding-inline: 10px; }
    .cleanup-card { padding: 15px; display: flex; flex-direction: column; min-height: 190px; }
    .cleanup-card {
      position: relative; height: 190px; min-height: 190px; overflow: visible;
    }
    .cleanup-card.unavailable { background: var(--surface-soft); color: var(--muted); box-shadow: none; }
    .cleanup-card .icon { width: 28px; height: 28px; color: var(--accent-text); margin-bottom: 9px; }
    .cleanup-card .icon svg { width: 28px; height: 28px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    .cleanup-card.unavailable .icon { color: var(--muted); }
    .cleanup-card .details { margin-top: 9px; color: var(--muted); font-size: 12px; }
    .cleanup-card h3 { min-height: 36px; line-height: 1.3; }
    .cleanup-card button { margin-top: auto; align-self: flex-end; }
    .cleanup-info {
      position: absolute; top: 13px; right: 13px; width: 20px; height: 20px;
      display: grid; place-items: center; border-radius: 50%; border: 1px solid #cfd7e3;
      color: var(--muted); background: var(--surface); font-size: 11px; font-weight: 700;
      cursor: help;
    }
    .cleanup-info .tooltip {
      position: absolute; right: 0; bottom: calc(100% + 8px); z-index: 4;
      width: 210px; padding: 9px 10px; border-radius: 8px;
      color: #fff; background: #243247; box-shadow: 0 8px 22px rgba(24, 34, 48, .2);
      font-size: 11px; font-weight: 450; line-height: 1.45;
      opacity: 0; transform: translateY(4px); pointer-events: none;
      transition: opacity .14s ease, transform .14s ease;
    }
    .cleanup-info:hover .tooltip, .cleanup-info:focus-visible .tooltip {
      opacity: 1; transform: translateY(0);
    }
    .service-controls { display: flex; align-items: center; gap: 8px; margin-bottom: 14px; }
    .service-controls input, .service-controls select {
      min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px;
      padding: 7px 10px; color: var(--text); background: var(--surface);
    }
    .service-controls input { min-width: 260px; }
    .list-controls { display: flex; align-items: center; gap: 8px; margin-bottom: 14px; }
    .list-controls input, .list-controls select {
      min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px;
      padding: 7px 10px; color: var(--text); background: var(--surface);
    }
    .list-controls input { min-width: 260px; }
    .list-controls .count { color: var(--muted); font-size: 12px; }
    .services-table th:first-child, .services-table td:first-child {
      width: 42px; text-align: center;
    }
    .services-table tbody tr { cursor: pointer; }
    .service-details {
      margin-top: 14px; padding: 16px 18px; border-radius: 10px;
      background: var(--surface); box-shadow: 0 1px 0 rgba(24, 34, 48, .05);
    }
    .service-details h3 { margin: 0 0 7px; font-size: 15px; color: var(--accent-text); }
    .service-details p { margin: 5px 0 0; color: var(--muted); line-height: 1.5; }
    .service-detail-grid {
      display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px 16px; margin-top: 12px;
    }
    .service-detail-grid span { color: var(--muted); font-size: 11px; }
    .service-detail-grid strong { display: block; margin-top: 3px; font-size: 12px; }
    .registry-table { table-layout: fixed; }
    .registry-table th:nth-child(1), .registry-table td:nth-child(1) { width: 56px; text-align: center; }
    .registry-table th:nth-child(2), .registry-table td:nth-child(2) { width: 21%; }
    .registry-table th:nth-child(3), .registry-table td:nth-child(3) { width: 17%; }
    .registry-table th:nth-child(4), .registry-table td:nth-child(4) { width: 17%; }
    .registry-table th:nth-child(5), .registry-table td:nth-child(5) { width: 28%; }
    .registry-table th:nth-child(6), .registry-table td:nth-child(6) { width: 72px; text-align: center; }
    .registry-table td, .registry-table th {
      overflow: hidden; text-overflow: ellipsis;
    }
    .registry-table select { display: block; max-width: 180px; margin-top: 6px; }
    .state-mark {
      width: 22px; height: 22px; display: inline-flex; align-items: center;
      justify-content: center; color: var(--muted); border-radius: 50%;
    }
    .state-mark svg {
      width: 19px; height: 19px; fill: none; stroke: currentColor;
      stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round;
    }
    .state-mark.good { color: #137333; background: #e9f7ef; }
    .state-mark.attention { color: #9a6700; background: #fff4ce; }
    .state-mark.failed { color: var(--danger); background: #fce8e6; }
    .loader {
      display: flex; align-items: center; gap: 10px; color: var(--muted);
      min-height: 120px;
    }
    .loader::before {
      content: ""; width: 20px; height: 20px; border-radius: 50%;
      border: 2px solid #d7e0eb; border-top-color: var(--primary);
      animation: spin .8s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    .update-button {
      position: relative;
      color: #6b4f00; background: #fef3d0; border-color: #efd99b;
    }
    .update-button::before {
      content: ""; position: absolute; right: -3px; top: -4px; z-index: 1;
      width: 8px; height: 8px; border-radius: 50%;
      border: 2px solid var(--surface);
      background: #d93025; box-shadow: 0 0 0 0 rgba(217, 48, 37, .42);
      animation: update-pulse 1.8s ease-out infinite;
    }
    .button-busy {
      position: relative; min-width: 112px; pointer-events: none;
    }
    .button-busy::after {
      content: ""; display: inline-block; width: 12px; height: 12px;
      margin-left: 7px; vertical-align: -2px; border-radius: 50%;
      border: 2px solid color-mix(in srgb, currentColor 35%, transparent);
      border-top-color: currentColor; animation: spin .75s linear infinite;
    }
    @keyframes update-pulse {
      0% { box-shadow: 0 0 0 0 rgba(217, 48, 37, .42); }
      70% { box-shadow: 0 0 0 7px rgba(217, 48, 37, 0); }
      100% { box-shadow: 0 0 0 0 rgba(217, 48, 37, 0); }
    }
    table { width: 100%; border-collapse: separate; border-spacing: 0; overflow: hidden; border-radius: 10px; background: var(--surface); }
    th { padding: 10px 12px; text-align: left; color: var(--muted); background: var(--surface-soft); font-size: 12px; font-weight: 650; }
    th { border-bottom: 2px solid color-mix(in srgb, var(--primary) 28%, transparent); }
    td { padding: 10px 12px; border-top: 1px solid #edf0f4; vertical-align: top; font-size: 13px; }
    tbody tr:hover { background: #f8faff; }
    tbody tr.selected { background: #eef4ff; }
    input[type="checkbox"], select { accent-color: var(--primary); }
    select {
      max-width: 180px; border: 1px solid #d8dee8; border-radius: 6px;
      padding: 6px 8px; color: var(--text); background: var(--surface);
    }
    .muted { color: var(--muted); }
    .chip { display: inline-block; border-radius: 999px; padding: 3px 8px; background: var(--surface-soft); color: var(--muted); font-size: 11px; font-weight: 650; }
    .setup-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    label.preference { display: flex; align-items: center; gap: 10px; padding: 14px; border-radius: 10px; background: var(--surface-soft); }
    label.preference span { flex: 1; }
    label.preference input { accent-color: var(--primary); width: 18px; height: 18px; }
    .wizard {
      max-width: 760px; margin: 0 auto; padding: 26px;
      background: var(--surface); border-radius: 14px;
      box-shadow: 0 8px 28px rgba(24, 34, 48, .08);
    }
    .wizard-progress {
      display: grid; grid-template-columns: repeat(7, 1fr);
      gap: 5px; margin-bottom: 22px;
    }
    .wizard-progress span { height: 4px; border-radius: 999px; background: #dfe5ed; }
    .wizard-progress span.complete {
      background: linear-gradient(90deg, var(--primary-hover), var(--primary));
    }
    .wizard-step { color: var(--accent-text); font-size: 12px; font-weight: 650; }
    .wizard h2 { margin: 8px 0; font-size: 23px; letter-spacing: -.02em; }
    .wizard > p { color: var(--muted); line-height: 1.6; max-width: 620px; }
    .wizard-choices {
      display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px; margin: 22px 0;
    }
    .wizard-choice {
      min-height: 92px; border: 1px solid #cfd7e3; border-radius: 10px;
      padding: 16px; text-align: left; color: var(--text); background: var(--surface);
      cursor: pointer;
      transition: border-color .16s ease, background .16s ease, box-shadow .16s ease;
    }
    .wizard-choice:hover {
      border-color: #92b4ec; box-shadow: 0 4px 14px rgba(24, 34, 48, .08);
    }
    .wizard-choice.active {
      border-color: var(--primary); background: var(--primary-soft); color: var(--accent-text);
    }
    .wizard-actions {
      display: flex; justify-content: space-between; align-items: center;
      margin-top: 22px;
    }
    .wizard-review { margin-top: 18px; display: grid; gap: 8px; }
    .wizard-review div {
      padding: 10px 12px; border-radius: 8px; background: var(--surface-soft);
    }
    .palette-layer { position: fixed; inset: 0; z-index: 20; display: flex; justify-content: center; align-items: flex-start; padding-top: 64px; background: rgba(32, 33, 36, .04); }
    .palette {
      width: min(760px, calc(100vw - 80px)); max-height: calc(100vh - 130px);
      display: flex; flex-direction: column; padding: 20px; background: var(--surface);
      border-radius: 14px;
      border-top: 3px solid color-mix(in srgb, var(--primary) 48%, transparent);
      box-shadow: 0 22px 65px rgba(24, 34, 48, .25), 0 3px 12px rgba(24, 34, 48, .12);
    }
    .palette header { align-items: center; }
    .palette h2 { margin: 0; font-size: 17px; }
    .palette-content { margin: 14px 0; max-height: 45vh; overflow: auto; color: var(--muted); white-space: pre-wrap; line-height: 1.55; font-family: "Cascadia Code", Consolas, monospace; font-size: 12px; }
    .palette .actions { display: flex; gap: 8px; justify-content: flex-end; }
    kbd { color: var(--muted); background: var(--surface-soft); border-radius: 4px; padding: 3px 6px; font-size: 11px; }
    @media (max-width: 1050px) {
      .cleanup-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .overview-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .power-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .app-store-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 820px) {
      .shell { grid-template-columns: 210px minmax(0, 1fr); }
      main { padding: 24px 20px; }
      .cleanup-grid, .overview-grid, .power-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
  `;
  constructor() {
    super(), this.page = "Overview", this.data = null, this.loading = !0, this.error = "", this.status = "", this.selected = /* @__PURE__ */ new Set(), this.bulkOption = "", this.serviceQuery = "", this.serviceState = "", this.serviceSearchField = "name", this.selectedServiceName = "", this.registryQuery = "", this.registryStatus = "", this.registrySearchField = "name", this.appQuery = "", this.appCategory = "", this.appSearchField = "name", this.appData = null, this.appDataLoading = !1, this.updateInfo = null, this.updateChecking = !1, this.updateInstalling = !1, this.palette = null, this.setupStep = 0, this.setupReview = null, this.settingsOpen = !1, this.themeMode = localStorage.getItem("wt-theme") || "system", this.accent = localStorage.getItem("wt-accent") || "blue", this.systemTheme = window.matchMedia("(prefers-color-scheme: dark)"), this.appVersion = "", this.loadSequence = 0, this.systemThemeChanged = () => {
      this.themeMode === "system" && this.applyAppearance();
    }, this.handleKey = (e) => {
      this.palette && (e.key === "Escape" && this.cancelPalette(), e.key === "Enter" && this.confirmPalette());
    };
  }
  connectedCallback() {
    super.connectedCallback(), this.applyAppearance(), this.systemTheme.addEventListener?.("change", this.systemThemeChanged), window.addEventListener("keydown", this.handleKey);
    let e = () => {
      this.load(this.page), window.pywebview.api.app_version().then((s) => {
        this.appVersion = s;
      }).catch(() => {
      });
    };
    window.pywebview?.api ? e() : window.addEventListener("pywebviewready", e, { once: !0 }), window.pywebview?.api ? this.checkForUpdates() : window.addEventListener("pywebviewready", () => this.checkForUpdates(), { once: !0 });
  }
  disconnectedCallback() {
    window.removeEventListener("keydown", this.handleKey), this.systemTheme.removeEventListener?.("change", this.systemThemeChanged), super.disconnectedCallback();
  }
  applyAppearance() {
    let e = this.themeMode === "dark" || this.themeMode === "system" && this.systemTheme.matches;
    this.setAttribute("data-theme", e ? "dark" : "light");
    let t = {
      blue: ["#0b57d0", "#0849af", "#dce8ff", "#193a68", "#8ab4f8"],
      indigo: ["#5b5bd6", "#4646b8", "#e8e8ff", "#34346f", "#b8b7ff"],
      teal: ["#087f8c", "#066772", "#dcf5f7", "#17464d", "#7bd5dc"]
    }, [s, i, a, o, l] = t[this.accent] || t.blue;
    this.style.setProperty("--primary", s), this.style.setProperty("--primary-hover", i), this.style.setProperty("--primary-soft", e ? o : a), this.style.setProperty("--accent-text", e ? l : s);
  }
  setTheme(e) {
    this.themeMode = e, localStorage.setItem("wt-theme", e), this.settingsOpen = !1, this.applyAppearance();
  }
  setAccent(e) {
    this.accent = e, localStorage.setItem("wt-accent", e), this.settingsOpen = !1, this.applyAppearance();
  }
  async load(e) {
    let t = ++this.loadSequence;
    this.page = e, this.loading = !0, this.error = "", this.status = `Loading ${e}...`, this.selected = /* @__PURE__ */ new Set(), this.bulkOption = "", e === "Apps" && (this.appQuery = "", this.appCategory = "", this.appSearchField = "name"), e === "Registry" && (this.registrySearchField = "name"), e === "Services" && (this.serviceSearchField = "name"), e === "Cleanup" && (this.appData = null), e === "Setup" && (this.setupStep = 0, this.setupReview = null);
    try {
      if (this.data = await window.pywebview.api.load_page(e), t !== this.loadSequence || this.page !== e) return;
      this.status = `Loaded ${e}.`;
    } catch (s) {
      if (t !== this.loadSequence || this.page !== e) return;
      this.error = String(s), this.status = `${e} failed.`;
    } finally {
      this.loading = !1;
    }
  }
  async refresh(e) {
    let t = ++this.loadSequence;
    this.page = e, this.loading = !0, this.error = "", this.status = `Refreshing ${e}...`;
    try {
      if (this.data = await window.pywebview.api.refresh_page(e), t !== this.loadSequence || this.page !== e) return;
      this.status = `Refreshed ${e}.`;
    } catch (s) {
      if (t !== this.loadSequence || this.page !== e) return;
      this.error = String(s), this.status = `${e} refresh failed.`;
    } finally {
      t === this.loadSequence && (this.loading = !1);
    }
  }
  async perform(e, t = {}) {
    e === "update" && (this.updateInstalling = !0);
    try {
      this.loading = !0, this.error = "";
      let s = await window.pywebview.api.perform(e, t);
      return this.status = s.message || "Operation complete.", s.update_not_needed && (this.updateInfo = null), s.restart_required ? (this.status = "Update is running in the background. The GUI will close and restart shortly.", window.setTimeout(async () => {
        try {
          await window.pywebview.api.restart();
        } catch {
          this.error = "", this.status = "Update completed, but the automatic restart could not be started. Reopen Windows Tweaks manually.";
        }
      }, 600), s) : (await this.load(this.page), s);
    } catch (s) {
      return e === "update" ? (this.error = "", this.status = "Update could not start automatically. Your current installation was left unchanged.") : (this.error = String(s), this.status = "Operation failed."), null;
    } finally {
      this.loading = !1, e === "update" && (this.updateInstalling = !1);
    }
  }
  async checkForUpdates(e = !1) {
    if (!(this.updateChecking || this.updateInstalling)) {
      if (this.updateChecking = !0, !e)
        try {
          let t = await window.pywebview.api.update_result();
          t && (this.error = "", this.status = t.error ? "Update did not finish. Your current installation is still available; try again later." : t.message || "Update completed.");
        } catch {
          this.error = "";
        }
      try {
        let t = e ? await window.pywebview.api.check_update() : await window.pywebview.api.update_notice(), s = t?.relationship || (t?.revisions_differ ? "behind" : "equal");
        if (this.updateInfo = s === "behind" ? t : null, e) {
          let i = t?.checkout || "unknown checkout", a = (t?.current_commit || "").slice(0, 8), o = (t?.remote_commit || "").slice(0, 8);
          this.status = {
            behind: `Update available on ${t?.branch}: ${a} -> ${o}. Checkout: ${i}`,
            equal: "Windows Tweaks is up to date.",
            ahead: "This installation already contains local changes; no remote update is needed.",
            diverged: "This checkout cannot update automatically. Your current installation was left unchanged.",
            equivalent: "Windows Tweaks is up to date."
          }[s] || `Unable to determine update status for ${i}.`;
        }
      } catch {
        this.updateInfo = null, e && (this.error = "", this.status = "Update check is temporarily unavailable. Try again later.");
      } finally {
        this.updateChecking = !1;
      }
    }
  }
  async openRepository(e = !1) {
    try {
      await window.pywebview.api.open_repository(e);
    } catch (t) {
      this.error = String(t);
    }
  }
  openPalette(e, t, s = null, i = {}) {
    this.palette = { title: e, text: t, action: s, payload: i };
  }
  cancelPalette() {
    this.palette = null;
  }
  async confirmPalette() {
    if (!this.palette) return;
    let { action: e, payload: t } = this.palette;
    this.palette = null, e && await this.perform(e, t);
  }
  renderNavigation() {
    let e = "";
    return d`<nav>${ze.map((t) => {
      let s = t.group !== e ? d`<div class="nav-group">${t.group}</div>` : "";
      return e = t.group, d`
        ${s}
        <button
          class=${this.page === t.name ? "active" : ""}
          aria-current=${this.page === t.name ? "page" : "false"}
          @click=${() => this.load(t.name)}
        >${v(t.icon)}<span>${t.name}</span></button>
      `;
    })}</nav>`;
  }
  renderOverview() {
    let e = [
      ["Setup", "sliders", this.data?.setup_saved ? "Choices saved" : "Setup required", "Protect features and review optional removals."],
      ["Registry", "registry", `${this.data?.selected_tweaks || 0} tweaks selected`, "Compare current and suggested values."],
      ["Apps", "apps", `${this.data?.selected_apps || 0} apps selected`, "Keep, protect, or mark apps for removal."],
      ["Services", "services", "Inspect service state", "Review startup, dependencies, and details."],
      ["Visual effects", "visual-effects", "Tune visual performance", "Control animation, dragging, shadows, and fonts."],
      ["Power & sleep", "power", "Tune power behavior", "Choose a plan and set AC/DC inactivity timeouts."],
      ["Startup", "startup", "Review startup entries", "Separate shortcuts and scheduled tasks."],
      ["Cleanup", "cleanup", "Review cleanup categories", "Run supported cleanup operations."],
      ["Registry backups", "backup", `${this.data?.backups || 0} complete`, "Inspect and restore recovery points."],
      ["Audit log", "audit", "Review local history", "See approved operations and results."]
    ];
    return d`<div class="overview-grid">${e.map(([t, s, i, a]) => d`
      <article class="card overview-card">
        <div class="overview-icon">${v(s)}</div>
        <h3>${t}</h3><p class="overview-summary">${i}</p><p>${a}</p>
        <button class="action" @click=${() => this.load(t)}>Open</button>
      </article>
    `)}</div>`;
  }
  renderSetup() {
    let e = this.data?.preferences || {};
    if (this.setupStep >= x.length)
      return d`
        <div class="wizard">
          <div class="wizard-step">Step ${x.length + 1} of ${x.length + 1}</div>
          <h2>Review your setup</h2>
          <p>These choices protect features and select defaults. Nothing changes until you review and apply the resulting tweaks later.</p>
          <div class="wizard-review">
            ${x.map((l) => {
        let c = !!e[l.key], g = l.inverted ? !c : c;
        return d`<div><strong>${l.title}</strong><br>${g ? l.yes : l.no}</div>`;
      })}
            <div><strong>Registry defaults</strong><br>${this.setupReview?.registry_defaults ?? "Reviewing..."} suggested tweaks</div>
            <div><strong>App removals</strong><br>${(this.data.selected_apps || []).length} preserved selections</div>
          </div>
          <div class="wizard-actions">
            <button class="action" @click=${() => {
        this.setupStep -= 1;
      }}>Back</button>
            <button class="action primary" @click=${() => this.perform("save_setup", {
        preferences: this.data.preferences,
        selected_apps: this.data.selected_apps || []
      })}>Save setup</button>
          </div>
        </div>`;
    let t = x[this.setupStep], s = !!e[t.key], i = t.inverted ? !s : s, a = (l) => {
      this.data.preferences[t.key] = t.inverted ? !l : l, this.requestUpdate();
    }, o = async () => {
      if (this.setupStep < x.length - 1) {
        this.setupStep += 1;
        return;
      }
      try {
        this.setupReview = await window.pywebview.api.setup_preview(this.data.preferences), this.setupStep += 1;
      } catch (l) {
        this.error = String(l);
      }
    };
    return d`
      <div class="wizard">
        <div class="wizard-progress">${x.map((l, c) => d`
          <span class=${c <= this.setupStep ? "complete" : ""}></span>
        `)}</div>
        <div class="wizard-step">Step ${this.setupStep + 1} of ${x.length + 1}</div>
        <h2>${t.title}</h2>
        <p>${t.description}</p>
        <div class="wizard-choices">
          <button class="wizard-choice ${i ? "active" : ""}" @click=${() => a(!0)}>
            ${t.yes}
          </button>
          <button class="wizard-choice ${i ? "" : "active"}" @click=${() => a(!1)}>
            ${t.no}
          </button>
        </div>
        <div class="wizard-actions">
          <button class="action" ?disabled=${this.setupStep === 0}
            @click=${() => {
      this.setupStep -= 1;
    }}>Back</button>
          <button class="action primary" @click=${o}>
            ${this.setupStep === x.length - 1 ? "Review choices" : "Continue"}
          </button>
        </div>
      </div>`;
  }
  renderRegistry() {
    let e = this.data?.results || [], t = e.flatMap(
      (n) => (n.values || []).map((p) => ({
        key: `${n.id}\0${p.name}`,
        item: n,
        value: p
      }))
    ), s = this.registryQuery.trim().toLowerCase(), i = t.filter((n) => {
      let b = {
        name: `${n.item.description || ""} ${n.item.id}`,
        description: n.item.description || "",
        id: n.item.id || "",
        value: n.value.name || "",
        path: `${n.item.hive || ""} ${n.item.subkey || ""}`,
        all: `${n.item.description || ""} ${n.item.id || ""} ${n.value.name || ""} ${n.item.hive || ""} ${n.item.subkey || ""}`
      }[this.registrySearchField].toLowerCase();
      return (!s || b.includes(s)) && (!this.registryStatus || n.value.status === this.registryStatus);
    }), a = i.filter(
      (n) => !(n.item.protected_by || []).length
    ), o = t.filter((n) => this.selected.has(n.key)), l = [...new Set(o.map((n) => n.item.id))], c = (n, p) => {
      let b = new Set(this.selected);
      for (let L of t)
        L.item.id === n.id && (p ? b.add(L.key) : b.delete(L.key));
      this.selected = b, this.bulkOption = "";
    }, g = (n) => {
      let p = new Set(this.selected);
      for (let b of a)
        n ? p.add(b.key) : p.delete(b.key);
      this.selected = p, this.bulkOption = "";
    }, m = async (n, p) => {
      n.value.desired = p, this.requestUpdate();
      try {
        await window.pywebview.api.perform("set_registry_values", {
          values: [{
            tweak_id: n.item.id,
            name: n.value.name,
            value: p
          }]
        }), this.status = `Saved option for ${n.item.id}.`;
      } catch (b) {
        this.error = String(b), await this.load("Registry");
      }
    }, h = (n) => n === "already_set" ? d`<span class="state-mark good" title=${n} aria-label=${n}>${v("check")}</span>` : n === "failed" ? d`<span class="state-mark failed" title=${n} aria-label=${n}>${v("error")}</span>` : n === "differs" || n === "pending" ? d`<span class="state-mark attention" title=${n} aria-label=${n}>${v("warning")}</span>` : d`<span class="state-mark" title=${n} aria-label=${n}>${v("skipped")}</span>`;
    return d`
      <div class="toolbar list-controls">
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Registry")}>Refresh</button>
        <input
          type="search"
          placeholder="Filter tweaks or values"
          value=${this.registryQuery}
          @input=${(n) => {
      this.registryQuery = n.target.value, this.requestUpdate();
    }}
          style="min-width: 220px; min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px; padding: 7px 10px;"
        >
        <select @change=${(n) => {
      this.registrySearchField = n.target.value, this.requestUpdate();
    }}>
          <option value="name" ?selected=${this.registrySearchField === "name"}>Name</option>
          <option value="description" ?selected=${this.registrySearchField === "description"}>Description</option>
          <option value="id" ?selected=${this.registrySearchField === "id"}>Tweak ID</option>
          <option value="value" ?selected=${this.registrySearchField === "value"}>Value name</option>
          <option value="path" ?selected=${this.registrySearchField === "path"}>Registry path</option>
          <option value="all" ?selected=${this.registrySearchField === "all"}>All fields</option>
        </select>
        <select @change=${(n) => {
      this.registryStatus = n.target.value, this.requestUpdate();
    }}>
          <option value="">All states</option>
          <option value="differs">Differs</option>
          <option value="already_set">Already set</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </select>
        <span class="muted">${l.length} tweak${l.length === 1 ? "" : "s"} selected</span>
        <span class="spacer"></span>
        <button class="action primary" ?disabled=${!l.length} @click=${() => this.openPalette(
      "Apply selected registry changes",
      e.filter((n) => l.includes(n.id)).map((n) => `${n.id}: ${n.status}`).join(`
`),
      "apply_registry",
      { ids: l }
    )}>Review selected</button>
      </div>
      <table class="registry-table"><thead><tr>
        <th><input type="checkbox"
          .checked=${a.length > 0 && a.every((n) => this.selected.has(n.key))}
          aria-label="Apply all registry tweaks"
          @change=${(n) => g(n.target.checked)}> Apply</th>
        <th>Tweak</th><th>Value</th><th>Current</th><th>Suggested</th><th>State</th>
      </tr></thead>
        <tbody>${i.map((n) => d`
          <tr class=${this.selected.has(n.key) ? "selected" : ""}>
            <td><input type="checkbox" .checked=${this.selected.has(n.key)}
              ?disabled=${!!(n.item.protected_by || []).length}
              title=${(n.item.protected_by || []).length ? `Protected by: ${n.item.protected_by.join(", ")}` : ""}
              aria-label=${`Include ${n.item.id} in apply plan`}
              @change=${(p) => c(n.item, p.target.checked)}></td>
            <td>${n.item.description || n.item.id}</td><td>${n.value.name || "(Default)"}</td>
            <td>${JSON.stringify(n.value.current)}</td>
            <td>
              ${JSON.stringify(n.value.desired)}
              ${n.value.options?.length ? d`
              <select @change=${(p) => m(n, JSON.parse(p.target.value))}>
                ${n.value.options.map((p) => d`
                  <option value=${JSON.stringify(p.value)}
                    ?selected=${JSON.stringify(p.value) === JSON.stringify(n.value.desired)}>
                    ${p.label}
                  </option>
                `)}
              </select>
              ` : ""}
            </td>
            <td>${h(n.value.status)}</td></tr>
        `)}</tbody>
      </table>`;
  }
  renderApps() {
    let e = this.data?.packages || [], t = this.appQuery.trim().toLowerCase(), s = e.filter((i) => {
      let o = {
        name: i.manifest_display_name || i.name || "",
        package: i.name || "",
        description: i.manifest_description || i.description || "",
        publisher: i.manifest_publisher_display_name || i.publisher || "",
        identity: i.package_full_name || i.family || "",
        all: [
          i.manifest_display_name,
          i.name,
          i.manifest_description,
          i.description,
          i.manifest_publisher_display_name,
          i.publisher,
          i.package_full_name,
          i.family,
          i.version,
          ...i.capabilities || [],
          ...i.extensions || [],
          ...(i.dependencies || []).map((l) => l.name)
        ].filter(Boolean).join(" ")
      }[this.appSearchField].toLowerCase();
      return (!t || o.includes(t)) && (!this.appCategory || i.classification === this.appCategory);
    });
    return d`
      <div class="list-controls">
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Apps")}>Refresh</button>
        <input type="search" placeholder="Search apps" value=${this.appQuery}
          @input=${(i) => {
      this.appQuery = i.target.value, this.requestUpdate();
    }}>
        <select @change=${(i) => {
      this.appSearchField = i.target.value, this.requestUpdate();
    }}>
          <option value="name" ?selected=${this.appSearchField === "name"}>Display name</option>
          <option value="package" ?selected=${this.appSearchField === "package"}>Package name</option>
          <option value="description" ?selected=${this.appSearchField === "description"}>Description</option>
          <option value="publisher" ?selected=${this.appSearchField === "publisher"}>Publisher</option>
          <option value="identity" ?selected=${this.appSearchField === "identity"}>Package identity</option>
          <option value="all" ?selected=${this.appSearchField === "all"}>All fields</option>
        </select>
        <select @change=${(i) => {
      this.appCategory = i.target.value, this.requestUpdate();
    }}>
          <option value="">All categories</option>
          <option value="recommended">Recommended</option>
          <option value="candidate">Candidate</option>
          <option value="protected">Protected</option>
          <option value="other">Other</option>
        </select>
        <span class="count">${s.length} of ${e.length} apps</span>
      </div>
      <div class="app-store-grid">${s.map((i) => {
      let a = xe(i);
      return d`
      <article class="card app-card" @click=${() => this.openPalette(
        i.manifest_display_name || i.name,
        [
          `Package: ${i.name}`,
          `Nickname: ${a}`,
          `Full name: ${i.package_full_name || "Unknown"}`,
          `Publisher: ${i.manifest_publisher_display_name || i.publisher || "Unknown"}`,
          `Version: ${i.version || "Unknown"} (${i.architecture || "Unknown architecture"})`,
          `Installed: ${i.installed_at || "Unknown"}`,
          `Install footprint: ${Math.round((i.install_size_bytes || 0) / 1048576)} MB across ${i.install_file_count || 0} files`,
          `Current-account data: ${Math.round((i.data_size_bytes || 0) / 1048576)} MB`,
          `Applications: ${(i.applications || []).map((l) => l.id || l.executable).filter(Boolean).join(", ") || "None reported"}`,
          `Capabilities: ${(i.capabilities || []).join(", ") || "None reported"}`,
          `Extensions: ${(i.extensions || []).join(", ") || "None reported"}`,
          `Dependencies: ${(i.dependencies || []).map((l) => l.name).join(", ") || "None reported"}`,
          `OS range: ${i.os_min_version || "Unknown"} - ${i.os_max_version_tested || "Unknown"}`,
          `Install state: ${(i.package_users || []).map((l) => `${l.user}: ${l.state}`).join(", ") || i.package_status || "Unknown"}`,
          "Data paths:",
          ...(i.data_locations || []).map(
            (l) => `  ${l.name}: ${Math.round((l.size_bytes || 0) / 1048576)} MB, ${l.file_count || 0} files \u2014 ${l.path}`
          ),
          "",
          i.manifest_description || i.description || "No description reported."
        ].join(`
`)
      )}>
        <div class="app-identity">
          <div class="app-icon" style=${`--app-color: ${Ne(i.name)}`}>
            ${i.manifest_logo_base64 ? d`<img src=${`data:${i.manifest_logo_mime || "image/png"};base64,${i.manifest_logo_base64}`} alt="">` : Ie(i)}
          </div>
          <div class="app-name">
            <h3>${a}</h3>
            <small>${i.manifest_publisher_display_name || i.publisher || "Unknown publisher"}</small>
          </div>
        </div>
        <span class="chip">${i.classification}</span>
        <p class="app-summary">${i.manifest_description || i.description || i.name}</p>
        <div class="app-stats">
          <span>${i.version || "Unknown"}</span>
          <span>Package ${Math.round((i.install_size_bytes || 0) / 1048576)} MB</span>
          <span>Data ${Math.round((i.data_size_bytes || 0) / 1048576)} MB</span>
        </div>
        <div class="toolbar"><span class="spacer"></span>
          <button class="action" @click=${(l) => {
        l.stopPropagation(), this.perform("app_decision", { names: [i.name], decision: "deselect" });
      }}>Keep</button>
          <button class="action" @click=${(l) => {
        l.stopPropagation(), this.perform("app_decision", { names: [i.name], decision: "select" });
      }}>Remove</button>
        </div>
      </article>
      `;
    })}</div>`;
  }
  renderServices() {
    let e = this.data?.items || [], t = this.serviceQuery.trim().toLowerCase(), s = e.filter((a) => {
      let l = {
        name: a.display_name || a.name || "",
        service: a.name || "",
        description: a.description || "",
        dependencies: (a.dependencies || []).join(" "),
        all: [
          a.display_name,
          a.name,
          a.description,
          ...a.dependencies || []
        ].filter(Boolean).join(" ")
      }[this.serviceSearchField].toLowerCase();
      return (!t || l.includes(t)) && (!this.serviceState || a.state?.toLowerCase() === this.serviceState);
    }), i = s.find((a) => a.name === this.selectedServiceName);
    return d`
      <div class="service-controls list-controls">
        <input type="search" placeholder="Search services" value=${this.serviceQuery}
          @input=${(a) => {
      this.serviceQuery = a.target.value, this.requestUpdate();
    }}>
        <select @change=${(a) => {
      this.serviceSearchField = a.target.value, this.requestUpdate();
    }}>
          <option value="name" ?selected=${this.serviceSearchField === "name"}>Display name</option>
          <option value="service" ?selected=${this.serviceSearchField === "service"}>Service name</option>
          <option value="description" ?selected=${this.serviceSearchField === "description"}>Description</option>
          <option value="dependencies" ?selected=${this.serviceSearchField === "dependencies"}>Dependencies</option>
          <option value="all" ?selected=${this.serviceSearchField === "all"}>All fields</option>
        </select>
        <select @change=${(a) => {
      this.serviceState = a.target.value, this.requestUpdate();
    }}>
          <option value="">All states</option>
          <option value="running">Running</option>
          <option value="stopped">Stopped</option>
        </select>
        <span class="muted">${s.length} of ${e.length} services</span>
        <span class="spacer"></span>
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Services")}>Refresh</button>
      </div>
      <table class="services-table"><thead><tr><th></th><th>Service</th><th>Startup</th><th>State</th><th>Dependencies</th><th></th></tr></thead>
      <tbody>${s.map((a) => {
      let o = a.state?.toLowerCase() === "running", l = a.start_mode?.toLowerCase() === "disabled", c = a.compatibility?.state === "not_applicable", g = (m, h) => this.openPalette(
        `${h} ${a.display_name || a.name}`,
        `Service: ${a.name}
Current state: ${a.state}
Startup: ${a.start_mode}`,
        "service",
        { name: a.name, action: m }
      );
      return d`
        <tr class=${i?.name === a.name ? "selected" : ""}
          @click=${() => {
        this.selectedServiceName = a.name, this.requestUpdate();
      }}>
          <td><input type="radio" name="selected-service" .checked=${i?.name === a.name}
            aria-label=${`Select ${a.display_name || a.name}`}></td>
          <td>${a.display_name || a.name}</td>
          <td>${a.start_mode}</td><td>${a.state}${a.delayed_auto ? " \xB7 delayed auto" : ""}</td>
          <td>${(a.dependencies || []).join(", ") || "None"}</td>
          <td>
            <span class="row-actions">
              <button class="action" ?disabled=${c && o}
                @click=${() => g(o ? "stop" : "start", o ? "Stop" : "Start")}>
                ${o ? "Stop" : "Start"}
              </button>
              <button class="action" ?disabled=${c && !l}
                @click=${() => g(l ? "enable" : "disable", l ? "Enable startup for" : "Disable")}>
                ${l ? "Enable" : "Disable"}
              </button>
            </span>
          </td></tr>`;
    })}</tbody></table>
      <article class="service-details">
        ${i ? d`
          <h3>${i.display_name || i.name}</h3>
          <p>${i.description || "No description reported."}</p>
          <div class="service-detail-grid">
            <div><span>Name</span><strong>${i.name}</strong></div>
            <div><span>Type</span><strong>${i.service_type || "Unknown"}</strong></div>
            <div><span>Dependencies</span><strong>${(i.dependencies || []).join(", ") || "None"}</strong></div>
            <div><span>Compatibility</span><strong>${i.compatibility?.reason || "Available"}</strong></div>
          </div>
        ` : d`<span class="muted">Select a service to inspect its description and compatibility details.</span>`}
      </article>`;
  }
  renderStartup() {
    let e = this.data?.items || [], t = [
      ["Startup items", e.filter((s) => s.provider !== "task")],
      ["Task Scheduler", e.filter((s) => s.provider === "task")]
    ];
    return d`${t.map(([s, i]) => d`
      <section style="margin-bottom: 24px">
        <h2>${s}</h2>
        <table><thead><tr><th>Item</th><th>Context</th><th>State</th><th>Source</th><th></th></tr></thead>
          <tbody>${i.map((a) => d`
            <tr><td>${a.name}</td><td>${a.target_exists === !1 ? "Broken reference" : "Available"}</td>
              <td>${a.enabled ? "Enabled" : "Disabled"}</td><td>${a.source}</td>
              <td>${a.can_toggle ? d`<button class="action" @click=${() => this.openPalette(
      `${a.enabled ? "Disable" : "Enable"} ${a.name}`,
      `${a.command || ""}
Source: ${a.source}`,
      "startup",
      { id: a.id, enabled: !a.enabled }
    )}>${a.enabled ? "Disable" : "Enable"}</button>` : d`
                <span class="chip" tabindex="0"
                  title="Startup-folder shortcuts are shown for inspection. This release cannot safely toggle the shortcut provider without moving or deleting the shortcut file.">
                  Read only
                </span>
              `}</td></tr>
          `)}</tbody>
        </table>
      </section>
    `)}`;
  }
  renderVisualEffects() {
    let e = this.data?.items || [];
    return d`
      <div class="visual-grid">${e.map((t) => d`
        <article class="card">
          <span class="chip">${t.enabled ? "Enabled" : "Disabled"}</span>
          <h3 style="margin-top: 10px">${t.name}</h3>
          <p>${t.description}</p>
          <button
            class="action ${t.enabled ? "" : "primary"}"
            @click=${() => this.openPalette(
      `${t.enabled ? "Disable" : "Enable"} ${t.name}`,
      `${t.description}

This changes the current Windows visual effect and is reversible.`,
      "visual_effect",
      { id: t.id, enabled: !t.enabled }
    )}
          >${t.enabled ? "Disable" : "Enable"}</button>
        </article>
      `)}</div>`;
  }
  renderPower() {
    let e = this.data?.plans || [], t = this.data?.settings || [];
    return d`
      <div class="card power-plan">
        <div>
          <h3>Active power plan</h3>
          <select value=${this.data?.active_plan || ""}
            @change=${(s) => {
      this.data.active_plan = s.target.value, this.requestUpdate();
    }}>
            ${e.map((s) => d`
              <option value=${s.id} ?selected=${s.id === this.data?.active_plan}>${s.name}</option>
            `)}
          </select>
        </div>
        <span class="spacer"></span>
        <button class="action primary" @click=${() => this.openPalette(
      "Change active power plan",
      `Activate ${e.find((s) => s.id === this.data.active_plan)?.name || this.data.active_plan}?`,
      "power_plan",
      { plan: this.data.active_plan }
    )}>Apply plan</button>
      </div>
      <div class="power-grid">${t.map((s) => d`
        <article class="card power-card">
          <h3>${s.name}</h3>
          <p>${s.description}</p>
          <div class="power-inputs">
            <label>Plugged in (minutes)
              <input type="number" min="0" step="1" value=${s.ac_minutes}
                @input=${(i) => {
      s.ac_minutes = Number.parseInt(i.target.value, 10) || 0;
    }}>
            </label>
            <label>On battery (minutes)
              <input type="number" min="0" step="1" value=${s.dc_minutes}
                @input=${(i) => {
      s.dc_minutes = Number.parseInt(i.target.value, 10) || 0;
    }}>
            </label>
          </div>
          <button class="action" @click=${() => this.openPalette(
      `Update ${s.name}`,
      `Plugged in: ${s.ac_minutes} minute(s)
On battery: ${s.dc_minutes} minute(s)

Use 0 for never.`,
      "power_timeout",
      { id: s.id, ac_minutes: s.ac_minutes, dc_minutes: s.dc_minutes }
    )}>Apply</button>
        </article>
      `)}</div>`;
  }
  renderCleanup() {
    let e = this.data?.items || [], t = e.filter((a) => a.supported), s = (a) => this.openPalette(
      `Run ${a.length} cleanup action${a.length === 1 ? "" : "s"}`,
      a.map((o) => `${o.name}
  ${o.description}`).join(`

`) + `

Recent and locked files are excluded.`,
      "cleanup",
      { ids: a.map((o) => o.id) }
    ), i = async () => {
      this.appDataLoading = !0, this.error = "";
      try {
        this.appData = await window.pywebview.api.analyze_app_data();
      } catch (a) {
        this.error = String(a);
      } finally {
        this.appDataLoading = !1;
      }
    };
    return d`
      <div class="toolbar"><button class="action" @click=${() => this.load("Cleanup")}>Refresh</button>
        <button class="action primary" ?disabled=${!t.length} @click=${() => s(t)}>Run all</button>
        <button class="action" ?disabled=${this.appDataLoading} @click=${i}>
          ${this.appDataLoading ? "Analyzing..." : "Analyze app data"}
        </button>
        <span>${t.length} compatible categories</span>
      </div>
      <div class="cleanup-grid">${e.map((a) => d`
        <article class="card cleanup-card ${a.supported ? "" : "unavailable"}">
          <span class="cleanup-info" tabindex="0" aria-label=${a.description}>i
            <span class="tooltip">${a.description}</span>
          </span>
          <div class="icon">${v(
      a.id === "recycle-bin" ? "trash" : a.id === "delivery-optimization" ? "sync" : a.id === "old-windows-temp" ? "windows" : a.id === "old-crash-dumps" ? "crash" : "files"
    )}</div>
          <h3>${a.name}</h3>
          <div class="details">${a.item_count == null ? "Size reported during cleanup" : `${a.item_count} items`}
            ${a.size_bytes == null ? "" : ` \xB7 ${Math.round(a.size_bytes / 1048576)} MB`}</div>
          <button class="action primary" ?disabled=${!a.supported} @click=${() => s([a])}>Run</button>
        </article>
      `)}</div>
      ${this.appData ? d`
        <section style="margin-top: 22px">
          <h2>App data inspection</h2>
          <p class="lede">
            ${Math.round(this.appData.summary.total_bytes / 1048576)} MB across the largest app folders;
            ${Math.round(this.appData.summary.known_cache_bytes / 1048576)} MB is in identified caches.
            This report does not delete anything.
          </p>
          <table><thead><tr><th>Owner / cache</th><th>Location</th><th>Type</th><th>Size</th><th>Files</th></tr></thead>
            <tbody>${this.appData.items.map((a) => d`
              <tr><td>${a.name}</td><td class="muted">${a.path}</td>
                <td><span class="chip">${a.kind === "known-cache" ? "Regenerable cache" : "Application data"}</span></td>
                <td>${Math.round(a.size_bytes / 1048576)} MB</td><td>${a.file_count}</td>
              </tr>
            `)}</tbody>
          </table>
        </section>
      ` : ""}`;
  }
  renderBackups() {
    let e = this.data?.backups || [];
    return d`<table><thead><tr><th>Created</th><th>Source</th><th>Values</th><th>Complete</th><th>Path</th></tr></thead>
      <tbody>${e.map((t) => d`<tr><td>${t.created_at}</td><td>${t.source}</td>
        <td>${t.value_count ?? "-"}</td><td>${t.complete ? "yes" : "no"}</td><td class="muted">${t.path}</td></tr>`)}</tbody></table>`;
  }
  renderAudit() {
    return d`<table><thead><tr><th>Time</th><th>Operation</th><th>Result</th><th>Changes</th></tr></thead>
      <tbody>${(this.data?.entries || []).map((e) => d`<tr><td>${e.timestamp}</td><td>${e.operation}</td>
        <td>${e.result}</td><td class="muted">${JSON.stringify(e.changes)}</td></tr>`)}</tbody></table>`;
  }
  renderAbout() {
    return d`<article class="card"><h3>Windows Tweaks</h3>
      <p>Lit Web Components hosted in a native pywebview window, with all Windows operations kept in the Python service layer.</p>
      <p>Nothing is changed until an action is explicitly reviewed and confirmed.</p>
    </article>`;
  }
  renderPage() {
    return this.page === "Overview" ? this.renderOverview() : this.page === "Setup" ? this.renderSetup() : this.page === "Registry" ? this.renderRegistry() : this.page === "Apps" ? this.renderApps() : this.page === "Services" ? this.renderServices() : this.page === "Visual effects" ? this.renderVisualEffects() : this.page === "Power & sleep" ? this.renderPower() : this.page === "Startup" ? this.renderStartup() : this.page === "Cleanup" ? this.renderCleanup() : this.page === "Registry backups" ? this.renderBackups() : this.page === "Audit log" ? this.renderAudit() : this.renderAbout();
  }
  render() {
    return d`
      <div class="shell">
        <aside>
          <img class="brand-icon" src="./brand-icon.png" alt="">
          <div class="brand">Windows Tweaks</div>
          <div class="preview">
            DESKTOP PREVIEW${this.appVersion ? ` \xB7 v${this.appVersion}` : ""}
          </div>
          ${this.renderNavigation()}
          <div class="github-footer">
            <button type="button" aria-label="Open Windows Tweaks on GitHub"
              title="Open project on GitHub" @click=${() => this.openRepository(!1)}>
              ${v("github")}
            </button>
            <button type="button" aria-label="Open GitHub stargazers page"
              title="Open the page where you can star the project" @click=${() => this.openRepository(!0)}>
              ${v("star")}
            </button>
          </div>
        </aside>
        <main>
          <header>
            <div><h1>${this.page}</h1><div class="description">${Te[this.page]}</div></div>
            ${this.updateInfo ? d`
              <button class="action update-button ${this.updateInstalling ? "button-busy" : ""}"
                ?disabled=${this.updateInstalling || this.updateChecking}
                @click=${() => this.openPalette(
      this.updateInfo.worktree_clean ? "Install update and restart" : "Update available",
      [
        `An update is available on ${this.updateInfo.branch || "the current branch"}.`,
        "",
        `Current: ${(this.updateInfo.current_commit || "").slice(0, 12)}`,
        `Available: ${(this.updateInfo.remote_commit || "").slice(0, 12)}`,
        `Commits: ${(this.updateInfo.commits || []).length}`,
        this.updateInfo.worktree_clean ? "The checkout is clean and the update is a verified fast-forward." : "The checkout has local changes; resolve them before updating.",
        "",
        ...(this.updateInfo.commits || []).map(
          (e, t) => `${t + 1}. ${e.subject} (${e.commit.slice(0, 8)}, ${e.author})`
        ),
        "",
        "The running GUI will close before pip refreshes the editable installation.",
        "After a successful install, Windows Tweaks will restart automatically.",
        "If pip fails, the helper records the error and restarts the previous GUI."
      ].join(`
`),
      this.updateInfo.worktree_clean ? "update" : null,
      { expected: this.updateInfo }
    )}>${this.updateInstalling ? "Updating..." : "Update available"}</button>
            ` : d`
              <button class="action ${this.updateChecking ? "button-busy" : ""}"
                ?disabled=${this.updateChecking || this.updateInstalling}
                @click=${() => this.checkForUpdates(!0)}>
                ${this.updateChecking ? "Checking..." : "Check updates"}
              </button>
            `}
            <div class="header-actions">
              <button
                class="settings-button"
                aria-label="Appearance settings"
                aria-expanded=${this.settingsOpen ? "true" : "false"}
                @click=${() => {
      this.settingsOpen = !this.settingsOpen;
    }}
              >${v("more")}</button>
              ${this.settingsOpen ? d`
                <div class="settings-popover">
                  <h3>Appearance</h3>
                  <fieldset>
                    <legend>Theme</legend>
                    <div class="theme-options">
                      ${["system", "light", "dark"].map((e) => d`
                        <button class=${this.themeMode === e ? "active" : ""}
                          @click=${() => this.setTheme(e)}>
                          ${e === "system" ? "Auto" : e[0].toUpperCase() + e.slice(1)}
                        </button>
                      `)}
                    </div>
                  </fieldset>
                  <fieldset>
                    <legend>Accent</legend>
                    <div class="accent-options">
                      ${[
      ["blue", "#0b57d0"],
      ["indigo", "#5b5bd6"],
      ["teal", "#087f8c"]
    ].map(([e, t]) => d`
                        <button class=${this.accent === e ? "active" : ""}
                          style="background: ${t}"
                          aria-label=${`${e} accent`}
                          title=${e}
                          @click=${() => this.setAccent(e)}></button>
                      `)}
                    </div>
                  </fieldset>
                </div>
              ` : ""}
            </div>
          </header>
          <div class="status ${this.error ? "error" : ""}">${this.error || this.status || "Ready."}</div>
          <section class="section">${this.loading ? d`
            <div class="loader" role="status" aria-live="polite">
              Loading ${this.page}...
            </div>
          ` : this.renderPage()}</section>
        </main>
      </div>
      ${this.palette ? d`<div class="palette-layer">
        <div class="palette" role="dialog" aria-modal="true">
          <header><h2>${this.palette.title}</h2><kbd>Esc cancel</kbd></header>
          <div class="palette-content">${this.palette.text}</div>
          <div class="actions">
            ${this.palette.action ? d`
              <button class="action" @click=${() => this.cancelPalette()}>Cancel</button>
              <button class="action primary" @click=${() => this.confirmPalette()}>Confirm</button>
            ` : d`
              <button class="action primary" @click=${() => this.cancelPalette()}>Close</button>
            `}
          </div>
        </div>
      </div>` : ""}
    `;
  }
};
customElements.define("windows-tweaks-app", te);
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
