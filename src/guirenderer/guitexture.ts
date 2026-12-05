import { Vector2, KeyboardInfo, KeyboardEventTypes } from 'babylonjs';
import { AdvancedDynamicTexture, Control, Button, Grid, Container, Rectangle } from "babylonjs-gui";
import { ipcRenderer } from 'electron';
import { GuiRenderer } from './guirenderer';
import { Infobox } from './infobox';
import { LegInfobox } from './leginfobox';
import { HubInfobox } from './hubinfobox';
import { DogInfobox } from './doginfobox';
import { ModeSelection } from './modeselection';
import { Settings } from './settings';
import { reservedNames } from '../tools';

export class GuiTexture {
  renderer: GuiRenderer;
  texture: AdvancedDynamicTexture;
  infoboxes: Infoboxes[] = [];
  modeSelection: ModeSelection;
  settings: Settings;
  topMenu: Grid;
  dragHelper: DragHelper;
  constructor(renderer: GuiRenderer) {
    this.renderer = renderer;
    this.renderer.scene.onKeyboardObservable.add(onKeyPress);
    this.texture = AdvancedDynamicTexture.CreateFullscreenUI("ui", true, this.renderer.scene);
    this.texture.idealHeight = 600;
    this.topMenu = new TopMenu(this);
    this.texture.addControl(this.topMenu);
    this.modeSelection = new ModeSelection();
    this.texture.addControl(this.modeSelection);
    this.settings = new Settings(renderer);
    this.texture.addControl(this.settings);
    this.dragHelper = new DragHelper(this);
    this.topMenu.updateLayout();
    window.addEventListener("resize", this.topMenu.updateLayout);
  }
  getScale() {
    return this.texture.getSize().height/this.texture.idealHeight;
  }
  toggleVisibility(container: Container) {
    const makeVisible = !container.isVisible;
    this.modeSelection.isVisible = false;
    this.settings.isVisible = false;
    this.topMenu.isPointerBlocker = makeVisible;
    container.isVisible = makeVisible;
  }
  removeInfobox(meshName: string) {
    this.infoboxes.filter(b => b.name === meshName).map(b => {
      this.texture.removeControl(b);
      b.removeControls();
    });
    this.infoboxes = this.infoboxes.filter(b => b.name !== meshName);
  }
  showInfobox(meshName: string, colorString: string) {
    const boxes = this.infoboxes.filter(b => b.name === meshName);
    if(boxes.length) {
      boxes.map(b => b.setColor(colorString));
      return;
    }
    let box;
    if(meshName.startsWith("leg")) box = new LegInfobox(meshName, colorString, this);
    else if(meshName.startsWith("hub")) box = new HubInfobox(meshName, colorString, this);
    else if(meshName === "dog") box = new DogInfobox(meshName, colorString, this);
    else box = new Infobox(meshName, colorString, this);
    this.infoboxes.push(box);
    this.texture.addControl(box);
  }
}

class DragHelper extends Container {
  guiTexture: GuiTexture;
  container: Container;
  startPosition: Vector2;
  constructor(guiTexture: GuiTexture) {
    super();
    this.guiTexture = guiTexture;
    this.isVisible = false;
    this.isPointerBlocker = true;
    this.zIndex = 30;
    this.onPointerMoveObservable.add((vec) => {
      if(this.container && this.startPosition) {
        this.container.leftInPixels = (vec.x - this.startPosition.x)/this.guiTexture.getScale();
        this.container.topInPixels = (vec.y - this.startPosition.y)/this.guiTexture.getScale();
        ipcRenderer.emit("notifyGuiDrag", "dragEvent", vec, this.guiTexture.getScale());
        if(!this.container.isVisible) {
          this.container.isVisible = true; // switch moveDummy to visible only on Pointer move
        }
      }
    });
    this.onPointerDownObservable.add(() => {
      // used if stopDrag was not called by container.onPointerUpObservable
      // when dragging poses from moves, "dropClickEvent" does not delete pose
      ipcRenderer.emit('stopGuiDrag', 'dropClickEvent', this.container);
      this.stopDrag();
    });
    ipcRenderer.on("startGuiDrag", (event, original, startPosition, moveDummy) => {
      if(moveDummy) {
        this.startPosition = new Vector2(original.widthInPixels,original.heightInPixels).scaleInPlace(0.5);
        this.container = original.clone();
        this.container.widthInPixels = original.widthInPixels; // fixed width
        this.container.verticalAlignment = Control.VERTICAL_ALIGNMENT_TOP;
        this.container.horizontalAlignment = Control.HORIZONTAL_ALIGNMENT_LEFT;
        this.container.scaleX = 0.9/this.guiTexture.getScale();
        this.container.scaleY = 0.9/this.guiTexture.getScale();
        this.container.isVisible = false; // switch to visible after Pointer move
        this.container.isEnabled = false;
        this.addControl(this.container);
      }
      else {
        this.container = original;
        this.startPosition = startPosition;
        this.startPosition.x -= this.container.leftInPixels;
        this.startPosition.y -= this.container.topInPixels;
      }
      this.isVisible = true;
      this.guiTexture.texture.addControl(this);
    });
    ipcRenderer.on("stopGuiDrag", () => this.stopDrag());
  }
  stopDrag = () => {
    this.removeControl(this.container);
    this.isVisible = false;
    this.guiTexture.texture.removeControl(this);
  }
}

const buildTopLegButton = (renderer, actionName, id) => {
  const button = Button.CreateSimpleButton("topMenuButton", "---");
  button.fontSize = "20px";
  button.thickness = 0;
  button.heightInPixels = 20;
  button.widthInPixels = 45;
  button.color = "#AA99FF";
  button.textBlock.textHorizontalAlignment = Control.HORIZONTAL_ALIGNMENT_RIGHT;
  button.onPointerEnterObservable.add(() => {
    button.color = "white";
    renderer.showPreview(actionName + id);
  });
  button.onPointerOutObservable.add(() => {
    button.color = "#AA99FF";
    renderer.showPreview(null);
  });
  button.onPointerDownObservable.add((info) => {
    ipcRenderer.send(actionName + id, "requestRotationSpeed", 1000*(1 - info.buttonIndex) as vec3);
    button.color = "red";
  });
  button.onPointerUpObservable.add(() => {
    ipcRenderer.send(actionName + id, "requestRotationSpeed", [0,0,0]);
    button.color = "lightgrey";
  });
  return button;
};

class ResponsiveGroup extends Rectangle {
  grid: Grid;
  buttons: Container[];
  constructor(id: string, buttons: Container[]) {
    super(id);
    this.buttons = buttons;
    this.thickness = 0;
    this.cornerRadius = 5;
    this.background = "#8877DD22";
    this.isPointerBlocker = true;
    this.grid = new Grid("responsiveGrid");
    this.addControl(this.grid);
  }
  updateLayout = (vert) => {
    this.buttons.forEach((btn) => this.grid.removeControl(btn));
    while (this.grid.rowCount > 0) this.grid.removeRowDefinition(0);
    while (this.grid.columnCount > 0) this.grid.removeColumnDefinition(0);
    if (vert) {
      this.grid.addColumnDefinition(1);
      this.buttons.forEach((btn, idx) => {
        this.grid.addRowDefinition(1 / 3);
        this.grid.addControl(btn, idx, 0);
      });
    } else {
      this.grid.addRowDefinition(1);
      this.buttons.forEach((btn, idx) => {
        this.grid.addColumnDefinition(1 / 3);
        this.grid.addControl(btn, 0, idx);
      });
    }
  }
  updateValues = (vec) => {
    this.buttons.forEach((btn, idx) => {
      btn.textBlock.text = vec[idx];
    });
  }
}

const printDegree = (rad: number) => (180*rad/Math.PI).toFixed(0) + "°";

class TopMenu extends Grid {
  guiTexture: GuiTexture;
  responsiveGroups = [];
  constructor(guiTexture: GuiTexture) {
    super();
    this.guiTexture = guiTexture;
    this.verticalAlignment = Control.VERTICAL_ALIGNMENT_TOP;
    this.paddingTop = "5px";
    this.paddingRight = "5px";
    this.paddingLeft = "5px";
    this.addColumnDefinition(0.3);
    this.addColumnDefinition(2, true);
    this.addColumnDefinition(0.3);
    this.addColumnDefinition(2, true);
    this.addColumnDefinition(0.3);
    this.addColumnDefinition(2, true);
    this.addColumnDefinition(0.1);
    const cmdGrid = new Grid("cmdGrid");
    cmdGrid.addRowDefinition(0.5);
    cmdGrid.addRowDefinition(2, true);
    cmdGrid.addRowDefinition(0.5);
    const slotButton = Button.CreateSimpleButton("slotButton", "BBENE");
    slotButton.horizontalAlignment = Control.HORIZONTAL_ALIGNMENT_LEFT;
    slotButton.textBlock.textHorizontalAlignment = Control.HORIZONTAL_ALIGNMENT_LEFT;
    slotButton.thickness = 0;
    slotButton.fontSize = "20px";
    slotButton.heightInPixels = 80;
    slotButton.widthInPixels = 100;
    slotButton.color = "#AA99FF";
    slotButton.onPointerClickObservable.add(() => guiTexture.toggleVisibility(guiTexture.modeSelection));
    cmdGrid.addControl(slotButton, 0, 0);
    const actionGrid = new Grid("actionGrid");
    actionGrid.addColumnDefinition(25, true);
    actionGrid.addColumnDefinition(0.1);
    actionGrid.addColumnDefinition(25, true);
    actionGrid.addColumnDefinition(0.1);
    actionGrid.addColumnDefinition(25, true);
    actionGrid.addColumnDefinition(0.8);
    const playButton = slotButton.clone();
    playButton.widthInPixels = 25;
    playButton.textBlock.text = "⯈";
    playButton.fontSize = "25px";
    playButton.onPointerClickObservable.add(() => ipcRenderer.send('executeSlot', 0x33));
    actionGrid.addControl(playButton, 0, 0);
    const deleteButton = playButton.clone();
    deleteButton.textBlock.text = "🗑";
    deleteButton.onPointerClickObservable.add(() => ipcRenderer.send('editSlot', 0x33, Buffer.alloc(30)));
    actionGrid.addControl(deleteButton, 0, 2);
    const editButton = playButton.clone();
    editButton.textBlock.text = "✎";
    actionGrid.addControl(editButton, 0, 4);
    cmdGrid.addControl(actionGrid, 2, 0);
    this.addControl(cmdGrid, 0, 0);
    const buildLegGroup = (actionName) => {
      const group = new ResponsiveGroup(actionName, ["Mount", "Top", "Bottom"].map(l => buildTopLegButton(this.guiTexture.renderer, actionName, l)));
      this.responsiveGroups.push(group);
      return group;
    };
    ipcRenderer.on('notifyLegRotation', (event, arg1, arg2) => {
      this.responsiveGroups.forEach(g => {
        if(g.name == arg1) g.updateValues(arg2.map(e => printDegree(e)));
      });
    });
    const leftGrid = new Grid("leftGrid");
    leftGrid.addRowDefinition(0.5);
    leftGrid.addRowDefinition(2, true);
    leftGrid.addRowDefinition(0.5);
    leftGrid.addControl(buildLegGroup("legFrontLeft"), 0, 0);
    leftGrid.addControl(buildLegGroup("legBackLeft"), 2, 0);
    this.addControl(leftGrid, 0, 2);
    const rightGrid = new Grid("rightGrid");
    rightGrid.addRowDefinition(0.5);
    rightGrid.addRowDefinition(2, true);
    rightGrid.addRowDefinition(0.5);
    rightGrid.addControl(buildLegGroup("legFrontRight"), 0, 0);
    rightGrid.addControl(buildLegGroup("legBackRight"), 2, 0);
    this.addControl(rightGrid, 0, 4);
    const settingsButton = Button.CreateSimpleButton("settingsButton", "⚙");
    settingsButton.horizontalAlignment = Control.HORIZONTAL_ALIGNMENT_RIGHT;
    settingsButton.fontSize = "30px";
    settingsButton.thickness = 0;
    settingsButton.heightInPixels = 30;
    settingsButton.widthInPixels = 30;
    settingsButton.color = "#AA99FF";
    settingsButton.onPointerClickObservable.add(() => {
      settingsButton.textBlock.rotation = guiTexture.settings.isVisible ? 0 : 0.2;
      guiTexture.toggleVisibility(guiTexture.settings);
    });
    this.addControl(settingsButton, 0, 6);
  }
  updateLayout = () => {
    const vert = window.innerWidth < 500;
    this.heightInPixels = vert ? 140 : 50;
    this.responsiveGroups.forEach(g => g.updateLayout(vert));
  }
};

  /*const modeDisplayButton = buildTopMenuButton(currentMode);
  modeDisplayButton.onPointerClickObservable.add(() => guiTexture.toggleVisibility(guiTexture.modeSelection));
  const storePoseButton = buildTopMenuButton("🖫");
  const deletePoseButton = buildTopMenuButton("🗑");
  ipcRenderer.on('notifyMode', (event, modeName, isKnown) => {
    currentMode = modeName;
    modeDisplayButton.textBlock.text = modeName;
    storePoseButton.isVisible = !isKnown;
    deletePoseButton.isVisible = isKnown && !reservedNames.includes(modeName);
    if(isKnown) grid.color = "lightgrey"
    else grid.color = "green";
  });
  let a = 0;
  const modeAnimation = () => {
    a += 0.2;
    modeDisplayButton.alpha = Math.sin(a)*0.2 + 0.8;
  };
  ipcRenderer.on('notifyModeQueue', (event, modeQueue) => {
    guiTexture.renderer.scene.onBeforeRenderObservable.removeCallback(modeAnimation);
    modeDisplayButton.alpha = 1;
    if(modeQueue.length) guiTexture.renderer.scene.onBeforeRenderObservable.add(modeAnimation);
  });
  storePoseButton.onPointerClickObservable.add(() => {
    ipcRenderer.send('storePose', currentMode);
  });
  deletePoseButton.onPointerClickObservable.add(() => {
    ipcRenderer.send('deleteMode', currentMode);
  });
  deletePoseButton.onPointerEnterObservable.add(() => grid.color = "red");
  deletePoseButton.onPointerOutObservable.add(() => grid.color = "lightgrey");
  storePoseButton.isVisible = false;
  deletePoseButton.isVisible = false;
  const settingsButton = buildTopMenuButton("⚙");
  settingsButton.onPointerClickObservable.add(() => {
    settingsButton.textBlock.rotation = guiTexture.settings.isVisible ? 0 : 0.2;
    guiTexture.toggleVisibility(guiTexture.settings);
  });*/


const onKeyPress = (kbInfo: KeyboardInfo) => {
  switch (kbInfo.type) {
    case KeyboardEventTypes.KEYDOWN:
      switch (kbInfo.event.key) {
        case " ":
          ipcRenderer.send('requestMode', "BUTTON");
          break;
        case "PrintScreen":
          ipcRenderer.send('storePose', currentMode);
          break;
        case "Delete":
          ipcRenderer.send('deleteMode', currentMode);
          break;
        case "a":
        case "A":
          ipcRenderer.send("dog", "requestPositionSpeed", [0, 0, 100]);
          break;
        case "d":
        case "D":
          ipcRenderer.send("dog", "requestPositionSpeed", [0, 0, -100]);
          break;
        case "w":
        case "W":
          ipcRenderer.send("dog", "requestPositionSpeed", [100, 0, 0]);
          break;
        case "s":
        case "S":
          ipcRenderer.send("dog", "requestPositionSpeed", [-100, 0, 0]);
          break;
        case "CapsLock":
          ipcRenderer.send("dog", "requestPositionSpeed", [0, 100, 0]);
          break;
        case "Shift":
          ipcRenderer.send("dog", "requestPositionSpeed", [0, -100, 0]);
          break;
      }
      break;
    case KeyboardEventTypes.KEYUP:
      ipcRenderer.send("dog", "requestPositionSpeed", [0, 0, 0]);
      break;
  }
}

let currentMode = "OFFLINE";
