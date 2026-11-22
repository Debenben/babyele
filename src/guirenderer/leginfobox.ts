import { TextBlock, Container, Control, Image, Ellipse, Rectangle } from "babylonjs-gui";
import { ipcRenderer } from 'electron';
import { Infobox, buildText } from './infobox';
import { GuiTexture } from './guitexture';

export class LegInfobox extends Infobox {
  gauge: Container;
  speedArrow: Indicator;
  speedBar: CircleBar;
  angleArrow: Indicator;
  tiltArrow: Indicator;
  rotationBar: CircleBar;
  rotationValue = 0;
  tiltValue = 0;
  speedValue = 0;
  infoText: TextBlock;

  constructor(name: string, preview: boolean, guiTexture: GuiTexture) {
    super(name, preview, guiTexture);
    this.addControls();
  }
  addControls() {
    this.gauge = buildAngleGauge(this);
    this.panel.addControl(this.gauge);
    ipcRenderer.on('notifyLegRotation', this.updateAngle);
    ipcRenderer.on('notifyTilt', this.updateTilt);
    ipcRenderer.on('notifyMotorSpeed', this.updateMotorSpeed);
    ipcRenderer.send(this.name.replace("Top","").replace("Bottom","").replace("Mount",""), "getProperties");
  }
  removeControls() {
    ipcRenderer.removeListener('notifyLegRotation', this.updateAngle);
    ipcRenderer.removeListener('notifyTilt', this.updateTilt);
    ipcRenderer.removeListener('notifyMotorSpeed', this.updateMotorSpeed);
  }
  updateTilt = (event, arg1, arg2) => {
    if(this.name.startsWith(arg1)) {
      this.tiltValue = extractCoordinate(arg2, this.name);
      this.tiltArrow.rotation = rotationToGauge(this.tiltValue);
      if(this.tiltArrow.highlight) {
	this.infoText.text = printDegree(this.tiltValue);
        this.rotationBar.currentValue = rotationToGauge(this.tiltValue);
	this.rotationBar.update();
      }
    }
  }
  updateAngle = (event, arg1, arg2) => {
    if(this.name.startsWith(arg1)) {
      this.rotationValue = extractCoordinate(arg2, this.name);
      if(this.angleArrow.highlight) {
        this.rotationBar.currentValue = rotationToGauge(this.rotationValue);
	this.rotationBar.update();
      }
      else {
        this.angleArrow.rotation = rotationToGauge(this.rotationValue);
        if(this.infoText.color == "black") this.infoText.text = printDegree(this.rotationValue);
	else if(this.tiltArrow.highlight) {
          this.rotationBar.toValue = rotationToGauge(this.rotationValue);
	  this.rotationBar.update();
        }
      }
    }
  }
  updateMotorSpeed = (event, arg1, arg2) => {
    if(this.name.startsWith(arg1)) {
      this.speedValue = extractCoordinate(arg2, this.name);
      if(this.speedArrow.highlight) {
	this.speedBar.currentValue = speedToGauge(this.speedValue);
	this.speedBar.update();
      }
      else {
        this.speedArrow.rotation = speedToGauge(this.speedValue);
      }
    }
  }
}

const printDegree = (rad: number) => (180*rad/Math.PI).toFixed(2) + "°";

class Indicator extends Container {
  highlight = false;
  select = false;
  arrowImage = new Image("arrow", "../public/arrow_u.svg");
  constructor(pix: number) {
    super();
    this.widthInPixels = pix;
    this.heightInPixels = pix;
    this.arrowImage.widthInPixels = 30;
    this.arrowImage.heightInPixels = 30;
    this.arrowImage.verticalAlignment = Control.VERTICAL_ALIGNMENT_TOP;
    this.addControl(this.arrowImage);
  }
  updateImage() {
    this.arrowImage.source = "../public/arrow_" + (this.select ? "s" : (this.highlight ? "h" : "u")) + ".svg";
  }
}

class SemiCircle extends Rectangle {
  circle = new Ellipse();
  pix = 0;
  constructor(pix: number, thickness: number) {
    super();
    this.pix = pix;
    this.widthInPixels = pix;
    this.heightInPixels = 0.5*pix;
    this.thickness = 0;
    this.circle.widthInPixels = pix;
    this.circle.heightInPixels = pix;
    this.circle.topInPixels = 0.25*pix;
    this.circle.thickness = thickness;
    this.circle.color = "lightgrey";
    this.circle.alpha = 0.6;
    this.addControl(this.circle);
  }
  setRotation(angle: number) {
    this.rotation = angle;
    this.topInPixels = -0.25*this.pix*Math.cos(angle);
    this.leftInPixels = 0.25*this.pix*Math.sin(angle);
  }
}

class CircleBar extends Container {
  topCirc: SemiCircle;
  bottomCirc: SemiCircle;
  currentValue = 0;
  toValue = 0;
  constructor(pix: number) {
    super();
    this.widthInPixels = pix;
    this.heightInPixels = pix;
    this.topCirc = new SemiCircle(pix, 0);
    this.bottomCirc = new SemiCircle(pix, 6);
    this.topCirc.circle.addControl(this.bottomCirc);
    this.isVisible = false;
    this.addControl(this.topCirc);
  }
  update() {
    const diff = this.toValue - this.currentValue;
    if((diff > 0 && diff < Math.PI) || (diff < 0 && diff < -Math.PI) ) {
      this.topCirc.setRotation(0.5*Math.PI + this.currentValue);
      this.bottomCirc.setRotation(diff - Math.PI);
    }
    else {
      this.topCirc.setRotation(0.5*Math.PI + this.toValue);
      this.bottomCirc.setRotation(-diff - Math.PI);
    }
  }
}

const extractCoordinate = (vec3: number[], partName: string) => {
  if(partName.endsWith("Mount")) return vec3[0];
  else if(partName.endsWith("Top")) return vec3[1];
  else if(partName.endsWith("Bottom")) return vec3[2];
}
const gaugeToRotation = (angle: number) => {
  return angle > 0 ? Math.PI - angle : -Math.PI - angle;
}
const rotationToGauge = gaugeToRotation;
const gaugeToSpeed = (angle: number) => {
  let speed = Math.round(4000*angle/Math.PI);
  if(speed > 1000) speed = 1000;
  else if (speed < -1000) speed = -1000;
  return speed;
}
const speedToGauge = (speed: number) => {
  return speed*Math.PI/4000;
}

const buildAngleGauge = (ibox: LegInfobox) => {
  const gauge = new Container();
  gauge.widthInPixels = 240;
  gauge.heightInPixels = 280;
  gauge.paddingBottomInPixels = -0.05*ibox.widthInPixels;
  gauge.paddingTopInPixels = 0.05*ibox.widthInPixels;
  const innerRadius = 80;
  const middleRadius = 110;
  const outerRadius = 140;

  ibox.speedBar = new CircleBar(2*outerRadius);
  gauge.addControl(ibox.speedBar);
  ibox.rotationBar = new CircleBar(2*innerRadius + 6);
  gauge.addControl(ibox.rotationBar);
  const scale = new Image("scale", "../public/dial.svg");
  gauge.addControl(scale);

  ibox.infoText = buildText("---");
  ibox.infoText.textHorizontalAlignment = Control.HORIZONTAL_ALIGNMENT_CENTER;
  gauge.addControl(ibox.infoText);

  ibox.speedArrow = new Indicator(2*outerRadius);
  gauge.addControl(ibox.speedArrow);

  ibox.angleArrow = new Indicator(2*middleRadius);
  ibox.angleArrow.arrowImage.rotation = Math.PI;
  gauge.addControl(ibox.angleArrow);

  ibox.tiltArrow = new Indicator(2*innerRadius);
  gauge.addControl(ibox.tiltArrow);

  const mouseOverlay = new Container();
  mouseOverlay.widthInPixels = gauge.widthInPixels;
  mouseOverlay.heightInPixels = gauge.heightInPixels;
  const gaugeOnPointer = (vec) => {
    const xval = vec.x - mouseOverlay.centerX;
    const yval = -vec.y + mouseOverlay.centerY;
    const radius = Math.sqrt(xval**2 + yval**2)/ibox.guiTexture.getScale();
    const angle = Math.atan2(xval, yval);
    if(radius < outerRadius && radius > middleRadius && Math.abs(angle) < 0.9 && !ibox.angleArrow.select && !ibox.tiltArrow.select) {
      ibox.speedArrow.highlight = true;
      ibox.angleArrow.highlight = false;
      ibox.tiltArrow.highlight  = false;
      ibox.speedArrow.rotation = (angle > Math.PI/4 ? Math.PI/4 : (angle < -Math.PI/4 ? -Math.PI/4 : angle));
      ibox.angleArrow.rotation = rotationToGauge(ibox.rotationValue);
      ibox.infoText.color = "lightgrey";
      ibox.infoText.text = gaugeToSpeed(angle).toString();
      ibox.speedBar.currentValue = speedToGauge(ibox.speedValue);
      ibox.speedBar.toValue = ibox.speedArrow.rotation;
      ibox.speedBar.update();
      if(ibox.speedArrow.select) {
        ipcRenderer.send(ibox.name, "requestRotationSpeed", gaugeToSpeed(angle));
      }
    }
    else if (radius < middleRadius && radius > innerRadius && !ibox.speedArrow.select && !ibox.tiltArrow.select) {
      ibox.speedArrow.highlight = false;
      ibox.angleArrow.highlight = true;
      ibox.tiltArrow.highlight  = false;
      ibox.speedArrow.rotation = speedToGauge(ibox.speedValue);
      ibox.angleArrow.rotation = angle;
      ibox.infoText.color = "lightgrey";
      ibox.infoText.text = printDegree(gaugeToRotation(angle));
      ibox.rotationBar.currentValue = rotationToGauge(ibox.rotationValue);
      ibox.rotationBar.toValue = angle;
      ibox.rotationBar.update();
      if(ibox.angleArrow.select){
        ipcRenderer.send(ibox.name, "requestRotationAngle", gaugeToRotation(angle));
      }
    }
    else if (radius < innerRadius && !ibox.speedArrow.select && !ibox.angleArrow.select) {
      ibox.speedArrow.highlight = false;
      ibox.angleArrow.highlight = false;
      ibox.tiltArrow.highlight  = true;
      ibox.speedArrow.rotation = speedToGauge(ibox.speedValue);
      ibox.angleArrow.rotation = rotationToGauge(ibox.rotationValue);
      ibox.infoText.color = "lightgrey";
      ibox.infoText.text = printDegree(ibox.tiltValue);
      ibox.rotationBar.currentValue = rotationToGauge(ibox.tiltValue);
      ibox.rotationBar.toValue = rotationToGauge(ibox.angleValue);
      // ibox.rotationBar.update(); is slow
      if(ibox.tiltArrow.select) {
        ipcRenderer.send(ibox.name, "requestSync");
      }
    }
    else if (!ibox.speedArrow.select && !ibox.angleArrow.select && !ibox.tiltArrow.select) {
      ibox.speedArrow.highlight = false;
      ibox.angleArrow.highlight = false;
      ibox.tiltArrow.highlight  = false;
      ibox.speedArrow.rotation = speedToGauge(ibox.speedValue);
      ibox.angleArrow.rotation = rotationToGauge(ibox.rotationValue);
      ibox.infoText.color = "black";
      ibox.infoText.text = printDegree(ibox.rotationValue);
    }
    ibox.speedArrow.updateImage();
    ibox.angleArrow.updateImage();
    ibox.tiltArrow.updateImage();
    ibox.speedBar.isVisible = ibox.speedArrow.highlight;
    ibox.rotationBar.isVisible = ibox.angleArrow.highlight || ibox.tiltArrow.highlight;
  };
  mouseOverlay.onPointerMoveObservable.add(gaugeOnPointer);
  mouseOverlay.onPointerOutObservable.add(gaugeOnPointer);
  mouseOverlay.onPointerDownObservable.add((vec) => {
    const xval = vec.x - mouseOverlay.centerX;
    const yval = -vec.y + mouseOverlay.centerY;
    const radius = Math.sqrt(xval**2 + yval**2)/ibox.guiTexture.getScale();
    const angle = Math.atan2(xval, yval);
    if(radius < outerRadius && radius > middleRadius && Math.abs(angle) < 0.9) {
      ibox.speedArrow.select = true;
    }
    else if (radius < middleRadius && radius > innerRadius) {
      ibox.angleArrow.select = true;
    }
    else if (radius < innerRadius) {
      ibox.tiltArrow.select = true;
    }
    gaugeOnPointer(vec);
  });
  mouseOverlay.onPointerUpObservable.add((vec) => {
    if(ibox.speedArrow.select) {
      ipcRenderer.send(ibox.name, "requestRotationSpeed", 0);
    }
    ibox.speedArrow.select = false;
    ibox.angleArrow.select = false;
    ibox.tiltArrow.select  = false;
    gaugeOnPointer(vec);
  });
  gauge.addControl(mouseOverlay);
  return gauge;
}
