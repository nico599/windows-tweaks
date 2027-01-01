var N=globalThis,T=N.ShadowRoot&&(N.ShadyCSS===void 0||N.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,L=Symbol(),X=new WeakMap,E=class{constructor(t,e,s){if(this._$cssResult$=!0,s!==L)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o,e=this.t;if(T&&t===void 0){let s=e!==void 0&&e.length===1;s&&(t=X.get(e)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),s&&X.set(e,t))}return t}toString(){return this.cssText}},tt=r=>new E(typeof r=="string"?r:r+"",void 0,L),D=(r,...t)=>{let e=r.length===1?r[0]:t.reduce((s,i,a)=>s+(n=>{if(n._$cssResult$===!0)return n.cssText;if(typeof n=="number")return n;throw Error("Value passed to 'css' function must be a 'css' function result: "+n+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+r[a+1],r[0]);return new E(e,r,L)},et=(r,t)=>{if(T)r.adoptedStyleSheets=t.map(e=>e instanceof CSSStyleSheet?e:e.styleSheet);else for(let e of t){let s=document.createElement("style"),i=N.litNonce;i!==void 0&&s.setAttribute("nonce",i),s.textContent=e.cssText,r.appendChild(s)}},j=T?r=>r:r=>r instanceof CSSStyleSheet?(t=>{let e="";for(let s of t.cssRules)e+=s.cssText;return tt(e)})(r):r;var{is:vt,defineProperty:bt,getOwnPropertyDescriptor:yt,getOwnPropertyNames:xt,getOwnPropertySymbols:_t,getPrototypeOf:wt}=Object,H=globalThis,st=H.trustedTypes,At=st?st.emptyScript:"",St=H.reactiveElementPolyfillSupport,k=(r,t)=>r,I={toAttribute(r,t){switch(t){case Boolean:r=r?At:null;break;case Object:case Array:r=r==null?r:JSON.stringify(r)}return r},fromAttribute(r,t){let e=r;switch(t){case Boolean:e=r!==null;break;case Number:e=r===null?null:Number(r);break;case Object:case Array:try{e=JSON.parse(r)}catch{e=null}}return e}},rt=(r,t)=>!vt(r,t),it={attribute:!0,type:String,converter:I,reflect:!1,useDefault:!1,hasChanged:rt};Symbol.metadata??=Symbol("metadata"),H.litPropertyMetadata??=new WeakMap;var m=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=it){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){let s=Symbol(),i=this.getPropertyDescriptor(t,s,e);i!==void 0&&bt(this.prototype,t,i)}}static getPropertyDescriptor(t,e,s){let{get:i,set:a}=yt(this.prototype,t)??{get(){return this[e]},set(n){this[e]=n}};return{get:i,set(n){let c=i?.call(this);a?.call(this,n),this.requestUpdate(t,c,s)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??it}static _$Ei(){if(this.hasOwnProperty(k("elementProperties")))return;let t=wt(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(k("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(k("properties"))){let e=this.properties,s=[...xt(e),..._t(e)];for(let i of s)this.createProperty(i,e[i])}let t=this[Symbol.metadata];if(t!==null){let e=litPropertyMetadata.get(t);if(e!==void 0)for(let[s,i]of e)this.elementProperties.set(s,i)}this._$Eh=new Map;for(let[e,s]of this.elementProperties){let i=this._$Eu(e,s);i!==void 0&&this._$Eh.set(i,e)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){let e=[];if(Array.isArray(t)){let s=new Set(t.flat(1/0).reverse());for(let i of s)e.unshift(j(i))}else t!==void 0&&e.push(j(t));return e}static _$Eu(t,e){let s=e.attribute;return s===!1?void 0:typeof s=="string"?s:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){let t=new Map,e=this.constructor.elementProperties;for(let s of e.keys())this.hasOwnProperty(s)&&(t.set(s,this[s]),delete this[s]);t.size>0&&(this._$Ep=t)}createRenderRoot(){let t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return et(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,e,s){this._$AK(t,s)}_$ET(t,e){let s=this.constructor.elementProperties.get(t),i=this.constructor._$Eu(t,s);if(i!==void 0&&s.reflect===!0){let a=(s.converter?.toAttribute!==void 0?s.converter:I).toAttribute(e,s.type);this._$Em=t,a==null?this.removeAttribute(i):this.setAttribute(i,a),this._$Em=null}}_$AK(t,e){let s=this.constructor,i=s._$Eh.get(t);if(i!==void 0&&this._$Em!==i){let a=s.getPropertyOptions(i),n=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:I;this._$Em=i;let c=n.fromAttribute(e,a.type);this[i]=c??this._$Ej?.get(i)??c,this._$Em=null}}requestUpdate(t,e,s,i=!1,a){if(t!==void 0){let n=this.constructor;if(i===!1&&(a=this[t]),s??=n.getPropertyOptions(t),!((s.hasChanged??rt)(a,e)||s.useDefault&&s.reflect&&a===this._$Ej?.get(t)&&!this.hasAttribute(n._$Eu(t,s))))return;this.C(t,e,s)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,e,{useDefault:s,reflect:i,wrapped:a},n){s&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,n??e??this[t]),a!==!0||n!==void 0)||(this._$AL.has(t)||(this.hasUpdated||s||(e=void 0),this._$AL.set(t,e)),i===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(e){Promise.reject(e)}let t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[i,a]of this._$Ep)this[i]=a;this._$Ep=void 0}let s=this.constructor.elementProperties;if(s.size>0)for(let[i,a]of s){let{wrapped:n}=a,c=this[i];n!==!0||this._$AL.has(i)||c===void 0||this.C(i,void 0,a,c)}}let t=!1,e=this._$AL;try{t=this.shouldUpdate(e),t?(this.willUpdate(e),this._$EO?.forEach(s=>s.hostUpdate?.()),this.update(e)):this._$EM()}catch(s){throw t=!1,this._$EM(),s}t&&this._$AE(e)}willUpdate(t){}_$AE(t){this._$EO?.forEach(e=>e.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(e=>this._$ET(e,this[e])),this._$EM()}updated(t){}firstUpdated(t){}};m.elementStyles=[],m.shadowRootOptions={mode:"open"},m[k("elementProperties")]=new Map,m[k("finalized")]=new Map,St?.({ReactiveElement:m}),(H.reactiveElementVersions??=[]).push("2.1.2");var J=globalThis,at=r=>r,z=J.trustedTypes,nt=z?z.createPolicy("lit-html",{createHTML:r=>r}):void 0,ht="$lit$",v=`lit$${Math.random().toFixed(9).slice(2)}$`,ut="?"+v,Et=`<${ut}>`,_=document,R=()=>_.createComment(""),P=r=>r===null||typeof r!="object"&&typeof r!="function",F=Array.isArray,kt=r=>F(r)||typeof r?.[Symbol.iterator]=="function",V=`[ 	
\f\r]`,C=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,ot=/-->/g,dt=/>/g,y=RegExp(`>|${V}(?:([^\\s"'>=/]+)(${V}*=${V}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),lt=/'/g,ct=/"/g,gt=/^(?:script|style|textarea|title)$/i,Z=r=>(t,...e)=>({_$litType$:r,strings:t,values:e}),d=Z(1),g=Z(2),zt=Z(3),w=Symbol.for("lit-noChange"),h=Symbol.for("lit-nothing"),pt=new WeakMap,x=_.createTreeWalker(_,129);function ft(r,t){if(!F(r)||!r.hasOwnProperty("raw"))throw Error("invalid template strings array");return nt!==void 0?nt.createHTML(t):t}var Ct=(r,t)=>{let e=r.length-1,s=[],i,a=t===2?"<svg>":t===3?"<math>":"",n=C;for(let c=0;c<e;c++){let o=r[c],p,u,l=-1,f=0;for(;f<o.length&&(n.lastIndex=f,u=n.exec(o),u!==null);)f=n.lastIndex,n===C?u[1]==="!--"?n=ot:u[1]!==void 0?n=dt:u[2]!==void 0?(gt.test(u[2])&&(i=RegExp("</"+u[2],"g")),n=y):u[3]!==void 0&&(n=y):n===y?u[0]===">"?(n=i??C,l=-1):u[1]===void 0?l=-2:(l=n.lastIndex-u[2].length,p=u[1],n=u[3]===void 0?y:u[3]==='"'?ct:lt):n===ct||n===lt?n=y:n===ot||n===dt?n=C:(n=y,i=void 0);let $=n===y&&r[c+1].startsWith("/>")?" ":"";a+=n===C?o+Et:l>=0?(s.push(p),o.slice(0,l)+ht+o.slice(l)+v+$):o+v+(l===-2?c:$)}return[ft(r,a+(r[e]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),s]},M=class r{constructor({strings:t,_$litType$:e},s){let i;this.parts=[];let a=0,n=0,c=t.length-1,o=this.parts,[p,u]=Ct(t,e);if(this.el=r.createElement(p,s),x.currentNode=this.el.content,e===2||e===3){let l=this.el.content.firstChild;l.replaceWith(...l.childNodes)}for(;(i=x.nextNode())!==null&&o.length<c;){if(i.nodeType===1){if(i.hasAttributes())for(let l of i.getAttributeNames())if(l.endsWith(ht)){let f=u[n++],$=i.getAttribute(l).split(v),U=/([.?@])?(.*)/.exec(f);o.push({type:1,index:a,name:U[2],strings:$,ctor:U[1]==="."?W:U[1]==="?"?K:U[1]==="@"?q:S}),i.removeAttribute(l)}else l.startsWith(v)&&(o.push({type:6,index:a}),i.removeAttribute(l));if(gt.test(i.tagName)){let l=i.textContent.split(v),f=l.length-1;if(f>0){i.textContent=z?z.emptyScript:"";for(let $=0;$<f;$++)i.append(l[$],R()),x.nextNode(),o.push({type:2,index:++a});i.append(l[f],R())}}}else if(i.nodeType===8)if(i.data===ut)o.push({type:2,index:a});else{let l=-1;for(;(l=i.data.indexOf(v,l+1))!==-1;)o.push({type:7,index:a}),l+=v.length-1}a++}}static createElement(t,e){let s=_.createElement("template");return s.innerHTML=t,s}};function A(r,t,e=r,s){if(t===w)return t;let i=s!==void 0?e._$Co?.[s]:e._$Cl,a=P(t)?void 0:t._$litDirective$;return i?.constructor!==a&&(i?._$AO?.(!1),a===void 0?i=void 0:(i=new a(r),i._$AT(r,e,s)),s!==void 0?(e._$Co??=[])[s]=i:e._$Cl=i),i!==void 0&&(t=A(r,i._$AS(r,t.values),i,s)),t}var B=class{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){let{el:{content:e},parts:s}=this._$AD,i=(t?.creationScope??_).importNode(e,!0);x.currentNode=i;let a=x.nextNode(),n=0,c=0,o=s[0];for(;o!==void 0;){if(n===o.index){let p;o.type===2?p=new O(a,a.nextSibling,this,t):o.type===1?p=new o.ctor(a,o.name,o.strings,this,t):o.type===6&&(p=new Y(a,this,t)),this._$AV.push(p),o=s[++c]}n!==o?.index&&(a=x.nextNode(),n++)}return x.currentNode=_,i}p(t){let e=0;for(let s of this._$AV)s!==void 0&&(s.strings!==void 0?(s._$AI(t,s,e),e+=s.strings.length-2):s._$AI(t[e])),e++}},O=class r{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,e,s,i){this.type=2,this._$AH=h,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=s,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode,e=this._$AM;return e!==void 0&&t?.nodeType===11&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=A(this,t,e),P(t)?t===h||t==null||t===""?(this._$AH!==h&&this._$AR(),this._$AH=h):t!==this._$AH&&t!==w&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):kt(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==h&&P(this._$AH)?this._$AA.nextSibling.data=t:this.T(_.createTextNode(t)),this._$AH=t}$(t){let{values:e,_$litType$:s}=t,i=typeof s=="number"?this._$AC(t):(s.el===void 0&&(s.el=M.createElement(ft(s.h,s.h[0]),this.options)),s);if(this._$AH?._$AD===i)this._$AH.p(e);else{let a=new B(i,this),n=a.u(this.options);a.p(e),this.T(n),this._$AH=a}}_$AC(t){let e=pt.get(t.strings);return e===void 0&&pt.set(t.strings,e=new M(t)),e}k(t){F(this._$AH)||(this._$AH=[],this._$AR());let e=this._$AH,s,i=0;for(let a of t)i===e.length?e.push(s=new r(this.O(R()),this.O(R()),this,this.options)):s=e[i],s._$AI(a),i++;i<e.length&&(this._$AR(s&&s._$AB.nextSibling,i),e.length=i)}_$AR(t=this._$AA.nextSibling,e){for(this._$AP?.(!1,!0,e);t!==this._$AB;){let s=at(t).nextSibling;at(t).remove(),t=s}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}},S=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,s,i,a){this.type=1,this._$AH=h,this._$AN=void 0,this.element=t,this.name=e,this._$AM=i,this.options=a,s.length>2||s[0]!==""||s[1]!==""?(this._$AH=Array(s.length-1).fill(new String),this.strings=s):this._$AH=h}_$AI(t,e=this,s,i){let a=this.strings,n=!1;if(a===void 0)t=A(this,t,e,0),n=!P(t)||t!==this._$AH&&t!==w,n&&(this._$AH=t);else{let c=t,o,p;for(t=a[0],o=0;o<a.length-1;o++)p=A(this,c[s+o],e,o),p===w&&(p=this._$AH[o]),n||=!P(p)||p!==this._$AH[o],p===h?t=h:t!==h&&(t+=(p??"")+a[o+1]),this._$AH[o]=p}n&&!i&&this.j(t)}j(t){t===h?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}},W=class extends S{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===h?void 0:t}},K=class extends S{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==h)}},q=class extends S{constructor(t,e,s,i,a){super(t,e,s,i,a),this.type=5}_$AI(t,e=this){if((t=A(this,t,e,0)??h)===w)return;let s=this._$AH,i=t===h&&s!==h||t.capture!==s.capture||t.once!==s.once||t.passive!==s.passive,a=t!==h&&(s===h||i);i&&this.element.removeEventListener(this.name,this,s),a&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}},Y=class{constructor(t,e,s){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=s}get _$AU(){return this._$AM._$AU}_$AI(t){A(this,t)}};var Rt=J.litHtmlPolyfillSupport;Rt?.(M,O),(J.litHtmlVersions??=[]).push("3.3.3");var mt=(r,t,e)=>{let s=e?.renderBefore??t,i=s._$litPart$;if(i===void 0){let a=e?.renderBefore??null;s._$litPart$=i=new O(t.insertBefore(R(),a),a,void 0,e??{})}return i._$AI(r),i};var G=globalThis,b=class extends m{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){let e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=mt(e,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return w}};b._$litElement$=!0,b.finalized=!0,G.litElementHydrateSupport?.({LitElement:b});var Pt=G.litElementPolyfillSupport;Pt?.({LitElement:b});(G.litElementVersions??=[]).push("4.2.2");var Mt=[{name:"Overview",icon:"home",group:"HOME"},{name:"Setup",icon:"sliders",group:"CONFIGURE"},{name:"Registry",icon:"registry",group:"REVIEW"},{name:"Apps",icon:"apps",group:"REVIEW"},{name:"Services",icon:"services",group:"REVIEW"},{name:"Startup",icon:"startup",group:"REVIEW"},{name:"Cleanup",icon:"cleanup",group:"REVIEW"},{name:"Registry backups",icon:"backup",group:"RECOVERY"},{name:"Audit log",icon:"audit",group:"RECOVERY"},{name:"About",icon:"about",group:"HELP"}],Ot={Overview:"Review saved choices, planned changes, and recovery options.",Setup:"Choose what to preserve, then review suggested changes.",Registry:"Review human-readable registry changes and their technical values.",Apps:"Decide which installed apps to keep, protect, or remove.",Services:"Inspect installed Windows services without changing them.",Startup:"Review startup entries and reversible startup changes.",Cleanup:"Review and run safe Windows-owned cleanup categories.","Registry backups":"Restore, export, or import registry backups.","Audit log":"Review commands executed and changes recorded locally.",About:"Learn about the desktop application and its safety model."};function $t(r){let t={home:g`<path d="m3 11 9-7 9 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-6h4v6"/>`,sliders:g`<path d="M6 3v18M12 3v18M18 3v18"/><circle cx="6" cy="8" r="2"/><circle cx="12" cy="15" r="2"/><circle cx="18" cy="7" r="2"/>`,registry:g`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M10 9v12M10 14h10"/>`,apps:g`<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>`,services:g`<circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3"/>`,startup:g`<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4Z"/>`,cleanup:g`<path d="m5 20 7-7"/><path d="m10 11 7-7 4 4-7 7Z"/><path d="m15 6 4 4"/>`,backup:g`<path d="M4 8a8 8 0 1 1 1 9"/><path d="M4 4v5h5"/><path d="M12 8v5l3 2"/>`,audit:g`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m7 8 1 1 2-3M12 8h5M7 14l1 1 2-3M12 14h5M7 19h10"/>`,about:g`<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><circle cx="12" cy="7" r=".8" fill="currentColor"/>`};return g`<svg viewBox="0 0 24 24" aria-hidden="true">${t[r]||t.about}</svg>`}var Q=class extends b{static properties={page:{type:String},data:{type:Object},loading:{type:Boolean},error:{type:String},selected:{type:Object},palette:{type:Object},status:{type:String}};static styles=D`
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
    * { box-sizing: border-box; }
    button, input, select { font: inherit; }
    .shell { display: grid; grid-template-columns: 248px minmax(0, 1fr); min-height: 100vh; }
    aside {
      display: flex; flex-direction: column; padding: 22px 20px 18px;
      background: rgba(255, 255, 255, .96); border-right: 1px solid #e4e8ee;
    }
    .brand { font-size: 15px; font-weight: 750; margin: 0 10px 6px; }
    .preview {
      align-self: flex-start; margin: 0 10px 18px; padding: 5px 9px;
      color: var(--primary); background: var(--primary-soft); border-radius: 6px;
      font-size: 11px; font-weight: 700; letter-spacing: .05em;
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
    nav button.active { color: var(--primary); background: var(--primary-soft); }
    nav svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    .sidebar-note { margin-top: auto; padding: 12px 10px 0; border-top: 1px solid #e3e7ed; font-weight: 650; color: var(--muted); font-size: 12px; }
    main { min-width: 0; padding: 32px 32px 24px; display: flex; flex-direction: column; }
    header { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; }
    h1 { margin: 0; font-size: 28px; letter-spacing: -.025em; }
    .description, .lede { color: var(--muted); line-height: 1.55; }
    .description { margin-top: 6px; }
    .status {
      margin: 22px 0 0; padding: 12px 15px; border-radius: 8px;
      background: var(--surface-soft); min-height: 44px; display: flex; align-items: center;
    }
    .status.error { color: var(--danger); background: #fce8e6; }
    .section { margin-top: 28px; min-height: 0; flex: 1; overflow: auto; }
    .section h2 { margin: 0 0 8px; font-size: 18px; }
    .lede { margin: 0 0 20px; }
    .toolbar { display: flex; gap: 8px; align-items: center; margin-bottom: 14px; }
    .spacer { flex: 1; }
    button.action {
      border: 0; border-radius: 7px; padding: 9px 14px; font-weight: 650; cursor: pointer;
      color: var(--primary); background: var(--surface);
      transition: box-shadow .16s ease, transform .16s ease, background .16s ease;
    }
    button.action.primary { color: #fff; background: var(--primary); }
    button.action:hover:not(:disabled) {
      transform: translateY(-1px); box-shadow: 0 5px 14px rgba(11, 87, 208, .2);
    }
    button.action:active:not(:disabled) { transform: translateY(0); box-shadow: 0 2px 5px rgba(11, 87, 208, .18); }
    button.action:disabled { color: #8a929e; background: #e5e9ef; cursor: default; box-shadow: none; }
    .overview-grid, .cleanup-grid, .app-grid { display: grid; gap: 16px; }
    .overview-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .cleanup-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .app-grid { grid-template-columns: 1fr; }
    .card {
      background: var(--surface); border-radius: 12px; padding: 20px;
      box-shadow: 0 1px 0 rgba(24, 34, 48, .05);
      transition: box-shadow .18s ease, transform .18s ease;
    }
    .card:hover { box-shadow: 0 7px 20px rgba(24, 34, 48, .08); transform: translateY(-1px); }
    .card h3 { margin: 0 0 7px; font-size: 15px; }
    .card p { margin: 0; color: var(--muted); line-height: 1.5; }
    .card button { margin-top: 16px; }
    .cleanup-card { padding: 15px; display: flex; flex-direction: column; min-height: 190px; }
    .cleanup-card.unavailable { background: var(--surface-soft); color: var(--muted); box-shadow: none; }
    .cleanup-card .icon { width: 24px; height: 24px; color: var(--primary); margin-bottom: 9px; }
    .cleanup-card.unavailable .icon { color: var(--muted); }
    .cleanup-card .details { margin-top: 9px; color: var(--muted); font-size: 12px; }
    .cleanup-card button { margin-top: auto; align-self: flex-end; }
    table { width: 100%; border-collapse: separate; border-spacing: 0; overflow: hidden; border-radius: 10px; background: var(--surface); }
    th { padding: 10px 12px; text-align: left; color: var(--muted); background: var(--surface-soft); font-size: 12px; font-weight: 650; }
    td { padding: 10px 12px; border-top: 1px solid #edf0f4; vertical-align: top; font-size: 13px; }
    tbody tr:hover { background: #f8faff; }
    .muted { color: var(--muted); }
    .chip { display: inline-block; border-radius: 999px; padding: 3px 8px; background: var(--surface-soft); color: var(--muted); font-size: 11px; font-weight: 650; }
    .setup-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    label.preference { display: flex; align-items: center; gap: 10px; padding: 14px; border-radius: 10px; background: var(--surface-soft); }
    label.preference span { flex: 1; }
    label.preference input { accent-color: var(--primary); width: 18px; height: 18px; }
    .palette-layer { position: fixed; inset: 0; z-index: 20; display: flex; justify-content: center; align-items: flex-start; padding-top: 64px; background: rgba(32, 33, 36, .04); }
    .palette {
      width: min(760px, calc(100vw - 80px)); max-height: calc(100vh - 130px);
      display: flex; flex-direction: column; padding: 20px; background: var(--surface);
      border-radius: 14px; box-shadow: 0 22px 65px rgba(24, 34, 48, .25), 0 3px 12px rgba(24, 34, 48, .12);
    }
    .palette header { align-items: center; }
    .palette h2 { margin: 0; font-size: 17px; }
    .palette-content { margin: 14px 0; max-height: 45vh; overflow: auto; color: var(--muted); white-space: pre-wrap; line-height: 1.55; font-family: "Cascadia Code", Consolas, monospace; font-size: 12px; }
    .palette .actions { display: flex; gap: 8px; justify-content: flex-end; }
    kbd { color: var(--muted); background: var(--surface-soft); border-radius: 4px; padding: 3px 6px; font-size: 11px; }
    @media (max-width: 1050px) {
      .cleanup-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    }
    @media (max-width: 820px) {
      .shell { grid-template-columns: 210px minmax(0, 1fr); }
      main { padding: 24px 20px; }
      .cleanup-grid, .overview-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
  `;constructor(){super(),this.page="Overview",this.data=null,this.loading=!0,this.error="",this.status="",this.selected=new Set,this.palette=null,this.handleKey=t=>{this.palette&&(t.key==="Escape"&&this.cancelPalette(),t.key==="Enter"&&this.confirmPalette())}}connectedCallback(){super.connectedCallback(),window.addEventListener("keydown",this.handleKey),window.pywebview?.api?this.load(this.page):window.addEventListener("pywebviewready",()=>this.load(this.page),{once:!0})}disconnectedCallback(){window.removeEventListener("keydown",this.handleKey),super.disconnectedCallback()}async load(t){this.page=t,this.loading=!0,this.error="",this.status=`Loading ${t}...`,this.selected=new Set;try{this.data=await window.pywebview.api.load_page(t),this.status=`Loaded ${t}.`}catch(e){this.error=String(e),this.status=`${t} failed.`}finally{this.loading=!1}}async perform(t,e={}){try{this.loading=!0,this.error="";let s=await window.pywebview.api.perform(t,e);return this.status=s.message||"Operation complete.",await this.load(this.page),s}catch(s){return this.error=String(s),this.status="Operation failed.",null}finally{this.loading=!1}}openPalette(t,e,s,i){this.palette={title:t,text:e,action:s,payload:i}}cancelPalette(){this.palette=null}async confirmPalette(){if(!this.palette)return;let{action:t,payload:e}=this.palette;this.palette=null,await this.perform(t,e)}renderNavigation(){let t="";return d`<nav>${Mt.map(e=>{let s=e.group!==t?d`<div class="nav-group">${e.group}</div>`:"";return t=e.group,d`
        ${s}
        <button
          class=${this.page===e.name?"active":""}
          aria-current=${this.page===e.name?"page":"false"}
          @click=${()=>this.load(e.name)}
        >${$t(e.icon)}<span>${e.name}</span></button>
      `})}</nav>`}renderOverview(){let t=[["Setup",this.data?.setup_saved?"Choices saved":"Setup required","Protect the features you use and choose optional app removals."],["Registry",`${this.data?.selected_tweaks||0} tweaks selected`,"Compare current values with configured changes."],["Apps",`${this.data?.selected_apps||0} apps selected`,"Keep, protect, or mark removable apps for review."],["Registry backups",`${this.data?.backups||0} complete`,"Inspect recovery points and restore when needed."]];return d`<div class="overview-grid">${t.map(([e,s,i])=>d`
      <article class="card"><h3>${e}</h3><p class="muted">${s}</p><p>${i}</p>
        <button class="action" @click=${()=>this.load(e)}>Open ${e}</button>
      </article>
    `)}</div>`}renderSetup(){let t=this.data?.preferences||{};return d`
      <div class="setup-list">
        ${Object.entries(t).map(([e,s])=>d`
          <label class="preference"><span>${e.replaceAll("_"," ")}</span>
            <input type="checkbox" ?checked=${s}
              @change=${i=>{this.data.preferences[e]=i.target.checked,this.requestUpdate()}}>
          </label>
        `)}
      </div>
      <div class="toolbar"><span class="spacer"></span><button class="action" @click=${()=>this.load("Setup")}>Reload</button>
        <button class="action primary" @click=${()=>this.perform("save_setup",{preferences:this.data.preferences,selected_tweaks:this.data.selected_tweaks||[],selected_apps:this.data.selected_apps||[]})}>Save choices</button>
      </div>`}renderRegistry(){let t=this.data?.results||[];return d`
      <div class="toolbar"><button class="action" @click=${()=>this.load("Registry")}>Refresh</button><span class="spacer"></span>
        <button class="action primary" ?disabled=${!t.length} @click=${()=>this.openPalette("Apply registry selection",t.map(e=>`${e.id}: ${e.status}`).join(`
`),"apply_registry",{ids:t.map(e=>e.id)})}>Preview and apply</button>
      </div>
      <table><thead><tr><th>Tweak</th><th>Value</th><th>Current</th><th>Configured</th><th>Status</th></tr></thead>
        <tbody>${t.flatMap(e=>(e.values||[]).map(s=>d`
          <tr><td>${e.description||e.id}</td><td>${s.name||"(Default)"}</td>
            <td>${JSON.stringify(s.current)}</td><td>${JSON.stringify(s.desired)}</td><td>${s.status}</td></tr>
        `))}</tbody>
      </table>`}renderApps(){return d`<div class="app-grid">${(this.data?.packages||[]).map(t=>d`
      <article class="card"><h3>${t.manifest_display_name||t.name}</h3>
        <p>${t.manifest_description||t.description||t.name}</p>
        <span class="chip">${t.classification}</span>
        <div class="toolbar"><span class="spacer"></span>
          <button class="action" @click=${()=>this.perform("app_decision",{names:[t.name],decision:"deselect"})}>Keep</button>
          <button class="action" @click=${()=>this.perform("app_decision",{names:[t.name],decision:"select"})}>Mark for removal</button>
          <button class="action" @click=${()=>this.perform("app_decision",{names:[t.name],decision:"protect"})}>Always keep</button>
        </div>
      </article>
    `)}</div>`}renderServices(){return d`<table><thead><tr><th>Service</th><th>Description</th><th>Startup</th><th>State</th><th>Dependencies</th></tr></thead>
      <tbody>${(this.data?.items||[]).map(t=>d`
        <tr><td>${t.display_name||t.name}</td><td>${t.description||"No description reported."}</td>
          <td>${t.start_mode}</td><td>${t.state}${t.delayed_auto?" \xB7 delayed auto":""}</td>
          <td>${(t.dependencies||[]).join(", ")||"None"}</td></tr>
      `)}</tbody></table>`}renderStartup(){return d`<table><thead><tr><th>Item</th><th>Context</th><th>State</th><th>Source</th><th></th></tr></thead>
      <tbody>${(this.data?.items||[]).map(t=>d`
        <tr><td>${t.name}</td><td>${t.target_exists===!1?"Broken reference":"Available"}</td>
          <td>${t.enabled?"Enabled":"Disabled"}</td><td>${t.source}</td>
          <td>${t.can_toggle?d`<button class="action" @click=${()=>this.openPalette(`${t.enabled?"Disable":"Enable"} ${t.name}`,`${t.command||""}
Source: ${t.source}`,"startup",{id:t.id,enabled:!t.enabled})}>${t.enabled?"Disable":"Enable"}</button>`:d`<span class="chip">Read only</span>`}</td></tr>
      `)}</tbody></table>`}renderCleanup(){let t=this.data?.items||[],e=t.filter(i=>i.supported),s=i=>this.openPalette(`Run ${i.length} cleanup action${i.length===1?"":"s"}`,i.map(a=>`${a.name}
  ${a.description}`).join(`

`)+`

Recent and locked files are excluded.`,"cleanup",{ids:i.map(a=>a.id)});return d`
      <div class="toolbar"><button class="action" @click=${()=>this.load("Cleanup")}>Refresh</button>
        <button class="action primary" ?disabled=${!e.length} @click=${()=>s(e)}>Run all</button>
        <span>${e.length} compatible categories</span>
      </div>
      <div class="cleanup-grid">${t.map(i=>d`
        <article class="card cleanup-card ${i.supported?"":"unavailable"}">
          <div class="icon">${$t(i.id==="recycle-bin"?"cleanup":i.id==="delivery-optimization"?"services":"cleanup")}</div>
          <h3>${i.name}</h3><p>${i.description}</p>
          <div class="details">${i.item_count==null?"Size reported during cleanup":`${i.item_count} items`}
            ${i.size_bytes==null?"":` \xB7 ${Math.round(i.size_bytes/1048576)} MB`}</div>
          <button class="action primary" ?disabled=${!i.supported} @click=${()=>s([i])}>Run</button>
        </article>
      `)}</div>`}renderBackups(){let t=this.data?.backups||[];return d`<table><thead><tr><th>Created</th><th>Source</th><th>Values</th><th>Complete</th><th>Path</th></tr></thead>
      <tbody>${t.map(e=>d`<tr><td>${e.created_at}</td><td>${e.source}</td>
        <td>${e.value_count??"-"}</td><td>${e.complete?"yes":"no"}</td><td class="muted">${e.path}</td></tr>`)}</tbody></table>`}renderAudit(){return d`<table><thead><tr><th>Time</th><th>Operation</th><th>Result</th><th>Changes</th></tr></thead>
      <tbody>${(this.data?.entries||[]).map(t=>d`<tr><td>${t.timestamp}</td><td>${t.operation}</td>
        <td>${t.result}</td><td class="muted">${JSON.stringify(t.changes)}</td></tr>`)}</tbody></table>`}renderAbout(){return d`<article class="card"><h3>Windows Tweaks</h3>
      <p>Lit Web Components hosted in a native pywebview window, with all Windows operations kept in the Python service layer.</p>
      <p>Nothing is changed until an action is explicitly reviewed and confirmed.</p>
    </article>`}renderPage(){return this.page==="Overview"?this.renderOverview():this.page==="Setup"?this.renderSetup():this.page==="Registry"?this.renderRegistry():this.page==="Apps"?this.renderApps():this.page==="Services"?this.renderServices():this.page==="Startup"?this.renderStartup():this.page==="Cleanup"?this.renderCleanup():this.page==="Registry backups"?this.renderBackups():this.page==="Audit log"?this.renderAudit():this.renderAbout()}render(){return d`
      <div class="shell">
        <aside>
          <div class="brand">Windows Tweaks</div><div class="preview">DESKTOP PREVIEW</div>
          ${this.renderNavigation()}
          <div class="sidebar-note">Changes are explicit</div>
        </aside>
        <main>
          <header><div><h1>${this.page}</h1><div class="description">${Ot[this.page]}</div></div></header>
          <div class="status ${this.error?"error":""}">${this.error||this.status||"Ready."}</div>
          <section class="section">${this.loading?d`<span class="muted">Loading...</span>`:this.renderPage()}</section>
        </main>
      </div>
      ${this.palette?d`<div class="palette-layer">
        <div class="palette" role="dialog" aria-modal="true">
          <header><h2>${this.palette.title}</h2><kbd>Esc cancel</kbd></header>
          <div class="palette-content">${this.palette.text}</div>
          <div class="actions">
            <button class="action" @click=${()=>this.cancelPalette()}>Cancel</button>
            <button class="action primary" @click=${()=>this.confirmPalette()}>Confirm</button>
          </div>
        </div>
      </div>`:""}
    `}};customElements.define("windows-tweaks-app",Q);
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
