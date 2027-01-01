# Modern view

A relationship view for Gramps 5.2, 6.0 and 6.1. It shows a person and the family around them in three ways: as cards, as a network and as a sphere you can turn.

## Where to find it

* **Relationships** in the navigator, then the menu View → **Modern view**
* **Charts** in the navigator, then the menu View → **Sphere** (network and sphere only)

## The three displays

Switch between them at the top right.

**Cards** show grandparents, parents, brothers and sisters, partners and children, with photos. Birth and death have lines of their own. If the text is long, the place moves to the next line.

**Network** shows ancestors and descendants, up to 10 generations each, with all other connections: godparents, witnesses, priests and associations. The boxes arrange themselves so that they do not overlap. The network shows at most 300 ancestors and descendants. If there are more, a note below the picture tells you how many are missing.

**Sphere** puts all connections on a ball. The active person is in front. Drag with the mouse to turn the ball. When you let go, the person in front becomes the new main person.

**Thread to the start person:** the person you open the view with is the start person. When you move on to ancestors or descendants, a line below the name shows the way you came. Click a name in it, or **Back to start person**, to go back. In the network and the sphere, the lines along the way have the same color. **Start here** makes the current person the start person. The button **Thread** hides or shows the thread and lets you choose its color.

**Tag colors:** people, families, events, places, sources and citations with a tag are written in the color of the tag. If there are several tags, the top one counts. Colors that are hard to read are shown a little darker or lighter. The tag itself does not change.

**Events and sources:** life events, godparents, witnesses, sources and other details of the active person are in the gramplet "Events and sources" in the sidebar on the right. If the sidebar does not show this gramplet, network and sphere draw the same details in a column of their own.

**Add and remove events:** in the panel "Life events", the plus button adds a new or an existing event to the person. You do not need to open the person editor. You can also right-click a person and choose **Add new event …**. The minus button takes an event away from the person after asking you. The event itself stays in the family tree, and Edit → Undo takes it back. A marriage belongs to the family, so it has no minus button.

**Blood relatives:** if partners share ancestors, the cards say so below the marriage, for example "first cousin". Point at it with the mouse to see the common ancestors. The view looks back 12 generations. Adoptive, step and foster parents do not count. To turn it off, click **Configure** in the toolbar and open the tab **Cards**.

## What the circle colors mean

* In front of an event: green = birth and baptism, orange = engagement, banns and marriage, brown = death and burial, gray = all other events
* In front of a person, and next to the ages below a marriage: blue = male, pink = female, gray = unknown
* In front of a tag at the top: the color of the tag

## How to use it

* Click a person: this person moves to the center
* Double-click: edit the person, event, family or citation
* Right-click: menu, for example with a link to the tool "Godparent connections"
* Mouse wheel: larger or smaller
* Dashed cards: add parents, a partner or a child
* **Links**: choose whether siblings, godparents, witnesses and others are shown

**Full screen:** network and sphere open on the whole screen. Press Esc to go back to Gramps. The check box **Show full screen when opening** turns this off.

**Slow computer?** Tick **Simple** in the sphere, or choose fewer **Levels**.

**Network from a reference list:** right-click a person or family in a "References" list and choose **Open network diagram**. It opens in its own window.

If an event has a picture, such as a page of a parish register, a small button next to the event opens it.

## Good to know

On first use, the view sets up two gramplets: "Events and sources" in the sidebar and "Event map" in the bottom bar, if that add-on is installed. If the map was in the sidebar, it moves to the bottom. Your other gramplets stay where they are. If you remove one of the two later, it stays away. To get it back, click the small arrow at the right end of the bar and choose "Add a gramplet".

The view itself only shows data. Your family tree changes only when you add, edit or remove something yourself.

## Languages

English and German, plus French, Dutch, Polish, Czech, Italian, Spanish, Swedish, Danish, Norwegian, Finnish, Icelandic, Portuguese, Hungarian and Slovenian. The add-on follows the language of Gramps. The translations were made with the help of Claude (AI) and have not been checked by native speakers. Corrections are welcome: the texts are in the folder `po`.

## Help and questions

Please ask in the Gramps forum: <https://gramps.discourse.group/t/10442>

## License

GNU General Public License, version 2 or later. See the file `COPYING`. There is no warranty.

Authors: Stefan Fleischmann, with the help of Claude (Anthropic)
