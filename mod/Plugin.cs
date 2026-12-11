using Il2CppInterop.Runtime;
using BepInEx;
using BepInEx.Unity.IL2CPP;
using Mirror;
using UnityEngine;
using Object = UnityEngine.Object;

namespace AssHostPanel;

[BepInPlugin("ass.hostpanel", "ASS Host Panel", "0.1.0")]
public sealed class Plugin : BasePlugin
{
    public override void Load() => AddComponent<Panel>();
}

public sealed class Panel : MonoBehaviour
{
    public Panel(IntPtr pointer) : base(pointer) { }
    private bool open;
    private string query = "", status = "";
    private Vector2 scroll;
    private float nextSpawn;
    private CursorLockMode previousLock;
    private bool previousVisible;
    private readonly List<GameObject> items = new();

    private static bool IsHost => NetworkServer.active && NetworkClient.active;

    private void Close()
    {
        if (!open) return;
        open = false;
        Cursor.lockState = previousLock;
        Cursor.visible = previousVisible;
    }

    public void Update()
    {
        if (!IsHost) { Close(); return; }
        if (Input.GetKeyDown(KeyCode.F8))
        {
            if (open) Close();
            else
            {
                previousLock = Cursor.lockState;
                previousVisible = Cursor.visible;
                open = true;
                Refresh();
            }
        }
        if (open && Input.GetKeyDown(KeyCode.Escape)) Close();
    }

    public void LateUpdate()
    {
        if (!open) return;
        Cursor.lockState = CursorLockMode.None;
        Cursor.visible = true;
    }

    public void OnDisable() => Close();

    private void Refresh()
    {
        items.Clear();
        var manager = NetworkManager.singleton;
        if (manager == null) return;
        // Only registered network prefabs with an Interactable component.
        // Never offer players, managers, or arbitrary scene objects.
        foreach (var prefab in manager.spawnPrefabs)
        {
            if (prefab == null || prefab.GetComponent<NetworkIdentity>() == null) continue;
            if (prefab.GetComponent<NetworkIdentity>().GetComponent<NetworkBehaviour>() == null) continue;
            bool interactable = false;
            foreach (var component in prefab.GetComponents<Component>())
            {
                if (component != null && component.GetIl2CppType().Name.Contains("Interactable"))
                    interactable = true;
            }
            if (interactable && !items.Contains(prefab)) items.Add(prefab);
        }
        items.Sort((a, b) => string.Compare(a.name, b.name, StringComparison.OrdinalIgnoreCase));
        status = $"Registered interactables: {items.Count}";
    }

    private void Spawn(GameObject prefab)
    {
        // Authority is checked at execution, not just when showing the panel.
        if (!IsHost || !items.Contains(prefab) || Time.unscaledTime < nextSpawn) return;
        var player = NetworkClient.localPlayer;
        if (player == null) { status = "Local player is not ready."; return; }
        nextSpawn = Time.unscaledTime + 0.5f;
        GameObject? instance = null;
        try
        {
            var t = player.transform;
            instance = Object.Instantiate(prefab, t.position + t.forward * 2f + Vector3.up * 0.5f, Quaternion.identity);
            NetworkServer.Spawn(instance);
            status = "Spawned: " + prefab.name;
        }
        catch (Exception e)
        {
            if (instance != null) Object.Destroy(instance);
            status = "Spawn failed; see BepInEx log.";
            Debug.LogError("ASS Host Panel: " + e);
        }
    }

    public void OnGUI()
    {
        if (!open || !IsHost) return;
        GUI.Box(new Rect(15, 15, 440, 570), "Host item spawner — F8 / Esc");
        GUILayout.BeginArea(new Rect(28, 45, 414, 525));
        GUILayout.Label("Spawn one item, two metres in front of the host.");
        query = GUILayout.TextField(query, 80);
        if (GUILayout.Button("Refresh registered items")) Refresh();
        scroll = GUILayout.BeginScrollView(scroll, GUILayout.Height(390));
        foreach (var prefab in items)
            if (prefab != null && prefab.name.Contains(query, StringComparison.OrdinalIgnoreCase)
                && GUILayout.Button(prefab.name)) Spawn(prefab);
        GUILayout.EndScrollView();
        GUILayout.Label(status);
        GUILayout.EndArea();
    }
}
