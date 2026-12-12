// React 19 sets props on custom elements as properties when the element has that property. Revideo's
// <revideo-player> (0.11) defines variables and sizing props as getter-only, so preview updates threw
// "Cannot set property variables ... which has only a getter" and blanked the page. Give it a setter
// that writes the attribute the element already observes (attributeChangedCallback -> setVariables).
// The element is registered lazily by @revideo/player-react, so patch it as soon as it is defined.
const patched = new WeakSet<CustomElementConstructor>();
export function patchRevideoPlayer(Element: CustomElementConstructor) {
 // Revideo stores a boolean on each instance. React supplies "true"/"false" strings.
 // Route those writes through the observed attribute so the core player actually
 // starts and pauses. Install before setProject reads the initial playback state.
 const prototype = Element.prototype;
 const original = prototype.setProject;
 if (original && !patched.has(Element)) {
   patched.add(Element);
   prototype.setProject = function (this: HTMLElement & {playing: boolean | string}, ...args: unknown[]) {
     if (!Object.getOwnPropertyDescriptor(this, 'playing')?.set) {
       let state = this.playing === true || this.playing === 'true';
       Object.defineProperty(this, 'playing', {
         configurable: true,
         get: () => state,
         set: (value: string | boolean) => {
           if (typeof value === 'string') this.setAttribute('playing', value);
           else state = value;
         },
       });
     }
     return original.apply(this, args);
   };
 }
 for (const name of ['variables', 'width', 'height', 'fps', 'quality']) {
  const descriptor = Object.getOwnPropertyDescriptor(Element.prototype, name);
  if (descriptor?.get && !descriptor.set) {
    Object.defineProperty(Element.prototype, name, {
      ...descriptor,
      set(this: HTMLElement, value: unknown) {
        if (value == null) this.removeAttribute(name);
        else this.setAttribute(name, typeof value === 'string' ? value : JSON.stringify(value));
      },
    });
  }
 }
}

if (typeof customElements !== 'undefined') {
  void customElements.whenDefined('revideo-player').then(patchRevideoPlayer);
}
