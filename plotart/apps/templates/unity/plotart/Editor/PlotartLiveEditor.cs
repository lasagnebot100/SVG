// Regler der Skizze im Inspector und Knöpfe, um Bild und Körper als Assets zu behalten.
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace PlotartLink
{
    [CustomEditor(typeof(PlotartLive))]
    public class PlotartLiveEditor : Editor
    {
        public override bool RequiresConstantRepaint() { return Application.isPlaying; }

        public override void OnInspectorGUI()
        {
            DrawDefaultInspector();
            var live = (PlotartLive)target;
            EditorGUILayout.Space();
            if (!Application.isPlaying) { EditorGUILayout.HelpBox("Auf Play drücken, um plotart zu verbinden.", MessageType.Info); return; }
            if (!live.Connected) { EditorGUILayout.HelpBox("Keine Verbindung. Läuft plotart?", MessageType.Warning); return; }
            if (live.Sketch != null) EditorGUILayout.LabelField(live.Sketch["title"] as string, EditorStyles.boldLabel);
            foreach (Dictionary<string, object> p in live.Sliders) Slider(live, p);
            if (GUILayout.Button("Neuer Zufall")) live.RandomSeed();
            EditorGUILayout.Space();
            if (GUILayout.Button("Bild als Asset behalten")) KeepPicture(live);
            if (live.bodies && GUILayout.Button("Körper als Asset behalten")) KeepMesh(live);
        }

        static void Slider(PlotartLive live, Dictionary<string, object> p)
        {
            string name = (string)p["name"], label = p["label"] as string ?? name;
            object value = p["value"];
            var choices = p["choices"] as List<object>;
            EditorGUI.BeginChangeCheck();
            if (choices != null && choices.Count > 0)
            {
                var labels = new string[choices.Count];
                int now = 0;
                for (int i = 0; i < labels.Length; i++)
                {
                    var pair = (List<object>)choices[i];
                    labels[i] = pair[1].ToString();
                    if (Equals(pair[0], value)) now = i;
                }
                now = EditorGUILayout.Popup(label, now, labels);
                value = ((List<object>)choices[now])[0];
            }
            else if (value is bool b) value = EditorGUILayout.Toggle(label, b);
            else if (value is double d && p["min"] is double lo && p["max"] is double hi)
                value = (double)EditorGUILayout.Slider(label, (float)d, (float)lo, (float)hi);
            else return;
            if (EditorGUI.EndChangeCheck()) { p["value"] = value; live.SetSlider(name, value); }
        }

        static string Folder()
        {
            Directory.CreateDirectory("Assets/plotart/Werke");
            return "Assets/plotart/Werke/";
        }

        static void KeepPicture(PlotartLive live)
        {
            string path = AssetDatabase.GenerateUniqueAssetPath(Folder() + "bild.png");
            File.WriteAllBytes(path, live.Texture.EncodeToPNG());
            AssetDatabase.ImportAsset(path);
            EditorGUIUtility.PingObject(AssetDatabase.LoadAssetAtPath<Texture2D>(path));
        }

        static void KeepMesh(PlotartLive live)
        {
            string path = AssetDatabase.GenerateUniqueAssetPath(Folder() + "koerper.asset");
            AssetDatabase.CreateAsset(UnityEngine.Object.Instantiate(live.Mesh), path);
            AssetDatabase.SaveAssets();
            EditorGUIUtility.PingObject(AssetDatabase.LoadAssetAtPath<Mesh>(path));
        }
    }
}
