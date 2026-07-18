/* SiteCreat general Polyfill: Dialog element */
/* support: IE11, Safari < 15.4, Firefox < 98 */
if (typeof HTMLDialogElement !== 'function') {
    const dialogCSS = 'dialog{position:absolute;left:0;right:0;width:-moz-fit-content;width:-webkit-fit-content;width:fit-content;height:-moz-fit-content;height:-webkit-fit-content;height:fit-content;margin:auto;border:solid;padding:1em;background:white;color:black;display:none}dialog[open]{display:block}';
    const style = document.createElement('style');
    style.textContent = dialogCSS;
    document.head.appendChild(style);

    HTMLDialogElement.prototype.show = function() { this.setAttribute('open', ''); };
    HTMLDialogElement.prototype.showModal = function() {
        this.setAttribute('open', '');
        this.style.position = 'fixed';
        this.style.top = '50%';
        this.style.left = '50%';
        this.style.transform = 'translate(-50%, -50%)';
        this.style.zIndex = '9999';
        const backdrop = document.createElement('div');
        backdrop.style.position = 'fixed';
        backdrop.style.top = '0';
        backdrop.style.left = '0';
        backdrop.style.width = '100%';
        backdrop.style.height = '100%';
        backdrop.style.background = 'rgba(0,0,0,0.5)';
        backdrop.style.zIndex = '9998';
        backdrop.id = 'dialog-backdrop';
        document.body.appendChild(backdrop);
    };
    HTMLDialogElement.prototype.close = function() {
        this.removeAttribute('open');
        const backdrop = document.getElementById('dialog-backdrop');
        if (backdrop) backdrop.remove();
    };
}
