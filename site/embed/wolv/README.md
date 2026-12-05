# Wiener Meistertafel einbetten

Die Ansicht verwendet dieselbe Datenquelle wie `/wolv/`: Die Meistertafel
zeigt Goldtitel; die Ranglisten zeigen Gold, Silber und Bronze. Sie enthält keine OLResults-Navigation und keinen
WOLV-Abgleich. Die Filter lassen sich zusammenklappen; die Bedienelemente
bleiben innerhalb des iFrames beim Scrollen sichtbar.

```html
<iframe src="https://jhilbert.github.io/olresults2/embed/wolv/"
        title="Wiener Meistertafel"
        width="100%" height="900"
        style="border:0; max-width:100%;"
        loading="lazy"></iframe>
```

Die Höhe ist an die einbettende Website anpassbar; der Inhalt scrollt im iFrame.
