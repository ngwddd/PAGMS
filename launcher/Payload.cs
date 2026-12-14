using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;

internal static class Payload
{
    static Stream Resource(string name)
    {
        return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
    }

    static string Hash(Stream input)
    {
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(input)).Replace("-", "").ToLowerInvariant();
    }

    internal static void Regular(string path)
    {
        if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
            throw new IOException("Linked paths are not supported.");
    }

    internal static void Folder(string path)
    {
        Directory.CreateDirectory(path);
        Regular(path);
    }

    static string Destination(string root, string name)
    {
        foreach (var part in name.Split('/'))
            if (part == "" || part == "." || part.EndsWith(".") || part.EndsWith(" ")
                || part.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0)
                throw new InvalidDataException();
        string full = Path.GetFullPath(Path.Combine(root, name));
        if (!full.StartsWith(root + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException();
        return full;
    }

    static Dictionary<string, string> Inventory()
    {
        var result = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        using (var input = new StreamReader(Resource("inventory")))
        {
            string row;
            while ((row = input.ReadLine()) != null)
                result.Add(row.Substring(65), row.Substring(0, 64));
        }
        return result;
    }

    // Check the complete tree before executing any code, including cached builds.
    static bool Valid(string root)
    {
        var remaining = Inventory();
        var pending = new Stack<string>();
        pending.Push(root);
        while (pending.Count > 0)
        {
            foreach (var path in Directory.GetFileSystemEntries(pending.Pop()))
            {
                Regular(path);
                if (Directory.Exists(path)) { pending.Push(path); continue; }
                string name = path.Substring(root.Length + 1).Replace('\\', '/');
                string hash;
                if (!remaining.TryGetValue(name, out hash)) return false;
                using (var input = File.OpenRead(path))
                    if (Hash(input) != hash) return false;
                remaining.Remove(name);
            }
        }
        return remaining.Count == 0;
    }

    internal static string Prepare(string home)
    {
        Folder(home);
        string apps = Path.Combine(home, "app");
        Folder(apps);
        string current = Path.Combine(apps, Build.Version);
        if (Directory.Exists(current))
        {
            Regular(current);
            if (Valid(current)) return current;
        }

        string stage = Path.Combine(apps, "tmp-" + Guid.NewGuid().ToString("N").Substring(0, 12));
        Folder(stage);
        try
        {
            var remaining = Inventory();
            using (Stream payload = Resource("portable"))
            {
                if (Hash(payload) != Build.Digest) throw new InvalidDataException();
                payload.Position = 0;
                using (var archive = new ZipArchive(payload, ZipArchiveMode.Read))
                {
                    string prefix = "PAGMS-v" + Build.Version + "/";
                    foreach (var entry in archive.Entries)
                    {
                        if (!entry.FullName.StartsWith(prefix, StringComparison.Ordinal))
                            throw new InvalidDataException();
                        string name = entry.FullName.Substring(prefix.Length);
                        string target = Destination(stage, name);
                        if (!remaining.Remove(name)) throw new InvalidDataException();
                        string parent = stage;
                        string[] parts = name.Split('/');
                        for (int i = 0; i < parts.Length - 1; i++)
                        {
                            parent = Path.Combine(parent, parts[i]);
                            Folder(parent);
                        }
                        using (var input = entry.Open())
                        using (var output = new FileStream(target, FileMode.CreateNew, FileAccess.Write))
                            input.CopyTo(output);
                    }
                }
            }
            if (remaining.Count != 0 || !Valid(stage)) throw new InvalidDataException();
            string old = null;
            if (Directory.Exists(current))
            {
                old = stage + "-previous";
                Directory.Move(current, old);
            }
            try { Directory.Move(stage, current); }
            catch
            {
                if (old != null && !Directory.Exists(current)) Directory.Move(old, current);
                throw;
            }
            return current;
        }
        finally
        {
            // Never clean a previous version or any part of the user data tree.
            try { if (Directory.Exists(stage)) Directory.Delete(stage, true); }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }
    }
}
